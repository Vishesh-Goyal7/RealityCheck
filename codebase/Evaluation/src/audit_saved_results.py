"""Audit preserved results without rescoring or inventing missing experiment data."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from phase7_runner import summarize, write_csv, write_markdown
from provenance import file_identity, runtime_metadata


def audit(input_path, output_dir):
    output_dir = Path(output_dir)
    if Path(input_path).resolve().parent == output_dir.resolve():
        raise ValueError('Audit must use a separate output directory')
    with open(input_path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    keys = [(r['model_name'], r['id']) for r in rows]
    if len(keys) != len(set(keys)):
        raise ValueError('Duplicate model/question pairs in saved results')
    for r in rows:
        r['legacy_outcome'] = r['outcome']
        if r['corrected_label'] == 'abstained_or_insufficient':
            r['outcome'] = 'lost_correct_to_abstention' if r['raw_label'] in {'correct', 'probably_correct'} else 'abstention'
        for key in ('raw_truth_score', 'corrected_truth_score', 'truth_score_delta'):
            r[key] = float(r[key])
    summary = summarize(rows)
    question_sets = {m: sorted(r['id'] for r in rows if r['model_name'] == m) for m in summary}
    missing_sources = sorted({r['source_file'] for r in rows if not
                              (Path(input_path).parent.parent / r['source_file']).exists()})
    output_dir.mkdir(parents=True, exist_ok=True)
    payload = {'input': file_identity(input_path), 'runtime': runtime_metadata(),
               'provenance_status': 'legacy scoring backend/configuration unknown; scores not regenerated',
               'summary': summary, 'question_ids': question_sets,
               'identical_question_sets': len({tuple(v) for v in question_sets.values()}) == 1,
               'missing_referenced_phase6_files': missing_sources,
               'unsupported_manuscript_metrics': ['claim accuracy', 'hallucination recall',
                    'claim correction success', 'evidence coverage', 'cache hit rate', 'ablation results'],
               'note': 'Statistical results are conditional on legacy automatic labels, not human factual judgments.'}
    (output_dir / 'audit.json').write_text(json.dumps(payload, indent=2) + '\n')
    write_markdown(summary, [], output_dir / 'audit_report.md')
    # Full transition matrix exposes uncertain and abstention losses.
    matrix = Counter((r['model_name'], r['raw_label'], r['corrected_label']) for r in rows)
    write_csv([{'model': m, 'raw_label': a, 'corrected_label': b, 'count': n}
               for (m, a, b), n in sorted(matrix.items())], output_dir / 'transitions.csv')
    # Blind independent review: no model, condition, system verdict or proxy scores.
    tasks, keymap = [], []
    for i, r in enumerate(rows):
        for condition in ('raw', 'corrected'):
            task_id = f'answer_{i:04d}_{0 if condition == "raw" else 1}'
            tasks.append({'task_id': task_id, 'question': r['question'],
                          'answer': r['llm_original_answer'] if condition == 'raw' else r['realitycheck_corrected_answer'],
                          'factual_correctness': '', 'answers_question': '', 'abstained': '',
                          'annotator_id': '', 'evidence_url': '', 'rationale': ''})
            keymap.append({'task_id': task_id, 'model_name': r['model_name'], 'id': r['id'], 'condition': condition})
    # Shuffle and replace IDs so condition cannot be inferred from the task ID.
    import random
    rng = random.Random(42)
    order = list(range(len(tasks)))
    rng.shuffle(order)
    blinded, mapping = [], []
    for index, old in enumerate(order):
        task_id = f'review_{index:05d}'
        blinded.append(dict(tasks[old], task_id=task_id))
        mapping.append(dict(keymap[old], task_id=task_id))
    write_csv(blinded, output_dir / 'answer_annotation_tasks.csv')
    write_csv(mapping, output_dir / 'annotation_key_PRIVATE.csv')
    print(json.dumps({'models': list(summary), 'records': len(rows), 'output': str(output_dir)}, indent=2))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', required=True)
    ap.add_argument('--output-dir', required=True)
    args = ap.parse_args()
    audit(args.input, args.output_dir)
