"""Factorized CoVe adaptation with saved prompts and independent checks.

Based on https://aclanthology.org/2024.findings-acl.212/ . This is a documented
adaptation to the project's short-answer setting, not the authors' implementation.
No external evidence or original draft is shown while answering each check.
"""
import argparse
import json
import re
import sys
from pathlib import Path

CODEBASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CODEBASE / 'Phase_2/src'))
from config import load_generation_config
from model_clients.watsonx_client import WatsonxChatClient
from output_cleaner import clean_response_text
from response_generator import SYSTEM_PROMPT
from provenance import file_identity, runtime_metadata


def factorized_cove(client, model_id, question, draft, on_call=None, reference_date=None):
    date_context = ""
    if reference_date:
        from datetime import date
        date.fromisoformat(reference_date)
        date_context = f"Reference date: {reference_date}. Use this for current age; preserve historical qualifications.\n"
    calls = []
    def ask(system, user):
        result = client.generate_answer(model_id=model_id, system_prompt=system, user_prompt=date_context + user)
        answer = clean_response_text(result.raw_text)
        if not answer:
            raise ValueError('Empty baseline response')
        calls.append({'system_prompt': system, 'user_prompt': date_context + user, 'response': answer,
                      'raw_api_response': getattr(result, 'raw_api_response', None)})
        if on_call:
            on_call(calls)
        return answer
    plan = ask('Plan exactly two concise factual verification questions, one per line. Output questions only.',
               f'Original question: {question}\nDraft answer: {draft}\nPlan independent checks of the factual claims in this draft.')
    questions = [re.sub(r'^\s*(?:\d+[.)]|[-*])\s*', '', line).strip() for line in plan.splitlines() if line.strip()]
    if len(questions) != 2 or any(not q.endswith('?') for q in questions):
        raise ValueError('CoVe plan must contain exactly two question lines; no silent fallback')
    checks = []
    for q in questions:
        # This request deliberately has no question context, draft or earlier checks.
        checks.append({'question': q, 'answer': ask(SYSTEM_PROMPT, q)})
    final = ask(SYSTEM_PROMPT,
                f'Question: {question}\nDraft: {draft}\nIndependent verification checks: {json.dumps(checks)}\n'
                'Revise the draft using these checks. Give only the final answer in at most three sentences.')
    return final, calls


def run(input_path, output_dir, reference_date=None):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=False)
    cfg = load_generation_config()
    client = WatsonxChatClient(cfg)
    records = json.loads(Path(input_path).read_text())
    output, trace = [], []
    metadata = {'method': 'factorized_cove_short_answer_adaptation', 'verification_questions': 2, 'reference_date': reference_date,
                'paper': 'https://aclanthology.org/2024.findings-acl.212/', 'input': file_identity(input_path),
                'runtime': runtime_metadata(), 'source': file_identity(__file__),
                'generation': {'temperature': cfg.temperature, 'top_p': cfg.top_p,
                               'max_completion_tokens': cfg.max_completion_tokens}, 'status': 'running'}
    def save():
        (out / 'manifest.json').write_text(json.dumps(metadata, indent=2) + '\n')
        (out / 'answers.json').write_text(json.dumps(output, indent=2) + '\n')
        (out / 'trace.json').write_text(json.dumps(trace, indent=2) + '\n')
    save()
    try:
        for r in records:
            expected = {'llama': cfg.llama_model_id, 'mistral': cfg.mistral_model_id, 'granite': cfg.granite_model_id}[r['model_name']]
            if expected != r['model_id']:
                raise ValueError('Baseline model must match the saved raw model exactly')
            trace.append({'id': r['id'], 'calls': []})
            def capture(calls):
                trace[-1]['calls'] = list(calls)
                save()
            answer, calls = factorized_cove(client, expected, r['question'], r['cleaned_response'], on_call=capture, reference_date=reference_date)
            output.append({'id': r['id'], 'question': r['question'], 'model_name': r['model_name'],
                           'model_id': expected, 'llm_original_answer': r['cleaned_response'],
                           'realitycheck_corrected_answer': answer, 'answer_status': 'cove_unjudged'})
            save()
        metadata['status'] = 'complete_unannotated'
    except BaseException as exc:
        metadata['status'] = 'failed_or_incomplete'
        metadata['error_type'] = type(exc).__name__
        raise
    finally:
        save()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--phase2-input', required=True)
    ap.add_argument('--output-dir', required=True)
    ap.add_argument("--reference-date", required=True)
    args = ap.parse_args()
    run(args.phase2_input, args.output_dir, args.reference_date)
