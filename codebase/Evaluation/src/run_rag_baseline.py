"""Question-only retrieval followed by a single grounded generation call.

No draft answer, benchmark source URL, gold answer, or curated seed is used to
construct retrieval queries. This is a simple RAG baseline, not WikiChat/Self-RAG.
"""
import argparse
import json
import sys
from pathlib import Path

CODEBASE = Path(__file__).resolve().parents[2]
for phase in ('Phase_2', 'Phase_4'):
    sys.path.insert(0, str(CODEBASE / phase / 'src'))
from config import load_generation_config
from model_clients.watsonx_client import WatsonxChatClient
from response_generator import SYSTEM_PROMPT
from output_cleaner import clean_response_text
from provenance import file_identity, runtime_metadata


def grounded_answer(client, retriever, model_id, question, reference_date=None):
    evidence = retriever.retrieve_for_claim({'question': question},
        {'claim_id': 'question_only', 'sentence_text': question, 'is_checkable': True})
    context = '\n'.join(c['text'] for c in evidence.get('evidence_chunks', []))
    if not context:
        return 'The retrieved evidence is insufficient to produce a reliable corrected answer.', {'evidence': evidence, 'model_call': None}
    prompt = f'Question: {question}\nRetrieved context:\n{context}\nAnswer using only the context. If it is insufficient, say so. Give at most three sentences.'
    if reference_date:
        from datetime import date
        date.fromisoformat(reference_date)
        prompt = f'Reference date: {reference_date}. Use this date for current age; evidenced birth dates permit arithmetic. Preserve qualifications; do not infer broader claims from narrower evidence.\n' + prompt
    response = client.generate_answer(model_id=model_id, system_prompt=SYSTEM_PROMPT, user_prompt=prompt)
    answer = clean_response_text(response.raw_text)
    if not answer:
        raise ValueError('Empty RAG response')
    return answer, {'evidence': evidence, 'system_prompt': SYSTEM_PROMPT, 'user_prompt': prompt,
                    'model_call': getattr(response, 'raw_api_response', None)}


def run(input_path, output_dir, reference_date=None):
    from embedder import EvidenceEmbedder
    from retriever import EvidenceRetriever
    from wiki_client import SourceAwareClient
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=False)
    cfg = load_generation_config()
    client = WatsonxChatClient(cfg)
    embedder = EvidenceEmbedder()
    retriever = EvidenceRetriever(source_client=SourceAwareClient(use_local_seed=False, cache_dir=str(out/'wiki_cache')), embedder=embedder)
    metadata = {'method': 'question_only_simple_rag', 'input': file_identity(input_path),
                'source': file_identity(__file__), 'runtime': runtime_metadata(),
                'embedding': embedder.metadata, 'local_seed_enabled': False, 'gold_sources_enabled': False, 'reference_date': reference_date,
                'generation': {'temperature': cfg.temperature, 'top_p': cfg.top_p,
                               'max_completion_tokens': cfg.max_completion_tokens}, 'status': 'running'}
    outputs, traces = [], []
    def save():
        for name, value in [('manifest',metadata), ('answers',outputs), ('trace',traces)]:
            (out/f'{name}.json').write_text(json.dumps(value,indent=2)+'\n')
    save()
    try:
        for r in json.loads(Path(input_path).read_text()):
            model_id = {'llama':cfg.llama_model_id,'mistral':cfg.mistral_model_id,'granite':cfg.granite_model_id}[r['model_name']]
            if model_id != r['model_id']:
                raise ValueError('RAG must use the same model as the saved raw answers')
            answer, trace = grounded_answer(client,retriever,model_id,r['question'],reference_date=reference_date)
            outputs.append({'id':r['id'],'question':r['question'],'model_name':r['model_name'],'model_id':model_id,
                            'llm_original_answer':r['cleaned_response'],'realitycheck_corrected_answer':answer,'answer_status':'rag_unjudged'})
            traces.append({'id':r['id'],**trace})
            save()
        metadata['status']='complete_unannotated'
    except BaseException as exc:
        metadata['status']='failed_or_incomplete'
        metadata['error_type']=type(exc).__name__
        raise
    finally:
        save()


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--phase2-input',required=True)
    ap.add_argument('--output-dir',required=True)
    ap.add_argument('--reference-date',required=True)
    args=ap.parse_args()
    run(args.phase2_input,args.output_dir,args.reference_date)
