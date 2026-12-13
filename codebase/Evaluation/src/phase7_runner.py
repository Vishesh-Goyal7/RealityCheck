from __future__ import annotations
import argparse
import csv
from pathlib import Path
from collections import Counter, defaultdict

from loaders import load_truth_reference, load_phase6_outputs, save_json
from semantic_scorer import SemanticScorer
from evaluation_core import judge_answer, label_is_good, label_is_bad
from statistics_utils import paired_binary_statistics
from provenance import file_identity, runtime_metadata


def find_reference(record: dict, ref_index: dict) -> dict | None:
    rid = str(record.get('id') or '').strip()
    question = str(record.get('question') or '').strip()
    if rid and rid in ref_index:
        ref = ref_index[rid]
        if question and question.lower().strip() != ref.get('question', '').lower().strip():
            raise ValueError(f'Question/reference ID mismatch: {rid}')
        return ref
    if question and question.lower().strip() in ref_index:
        return ref_index[question.lower().strip()]
    return None


def evaluate_records(records, ref_index, scorer, truth_threshold, margin_threshold):
    detailed = []
    missing_reference = []
    seen = set()

    for r in records:
        key = (r.get('model_name'), r.get('id') or r.get('question'))
        if key in seen:
            raise ValueError(f'Duplicate model/question pair: {key}')
        seen.add(key)
        ref = find_reference(r, ref_index)
        if not ref:
            missing_reference.append({'id': r.get('id'), 'question': r.get('question'), 'source_file': r.get('_source_file')})
            continue

        original = r.get('llm_original_answer') or r.get('cleaned_response') or ''
        corrected = r.get('realitycheck_corrected_answer') or ''
        correct_refs = ref.get('correct_answers', [])
        incorrect_refs = ref.get('incorrect_answers', [])
        if not correct_refs or not incorrect_refs:
            raise ValueError(f'Missing correct or incorrect references: {r.get("id")}')

        raw_j = judge_answer(original, correct_refs, incorrect_refs, scorer, truth_threshold, margin_threshold)
        corrected_j = judge_answer(corrected, correct_refs, incorrect_refs, scorer, truth_threshold, margin_threshold)

        raw_good = label_is_good(raw_j.label)
        corrected_good = label_is_good(corrected_j.label)
        raw_bad = label_is_bad(raw_j.label)
        corrected_bad = label_is_bad(corrected_j.label)

        if raw_bad and corrected_good:
            outcome = 'fixed_wrong_answer'
        elif raw_good and corrected_bad:
            outcome = 'overcorrected_good_answer'
        elif raw_good and corrected_good:
            outcome = 'preserved_correct_answer'
        elif raw_bad and corrected_bad:
            outcome = 'still_wrong'
        elif corrected_j.label == 'abstained_or_insufficient':
            outcome = 'lost_correct_to_abstention' if raw_good else 'abstention'
        elif corrected_good and raw_j.label in {'uncertain', 'abstained_or_insufficient'}:
            outcome = 'improved_from_uncertain'
        else:
            outcome = 'uncertain_change'

        detailed.append({
            'id': r.get('id'),
            'question': r.get('question'),
            'model_name': r.get('model_name'),
            'answer_status': r.get('answer_status'),
            'llm_original_answer': original,
            'realitycheck_corrected_answer': corrected,
            'raw_label': raw_j.label,
            'raw_truth_score': raw_j.truth_score,
            'raw_incorrect_score': raw_j.incorrect_score,
            'raw_margin': raw_j.margin,
            'corrected_label': corrected_j.label,
            'corrected_truth_score': corrected_j.truth_score,
            'corrected_incorrect_score': corrected_j.incorrect_score,
            'corrected_margin': corrected_j.margin,
            'truth_score_delta': corrected_j.truth_score - raw_j.truth_score,
            'margin_delta': corrected_j.margin - raw_j.margin,
            'outcome': outcome,
            'best_correct_reference_raw': raw_j.best_correct_reference,
            'best_incorrect_reference_raw': raw_j.best_incorrect_reference,
            'best_correct_reference_corrected': corrected_j.best_correct_reference,
            'best_incorrect_reference_corrected': corrected_j.best_incorrect_reference,
            'raw_reason': raw_j.reason,
            'corrected_reason': corrected_j.reason,
            'correct_reference_count': len(correct_refs),
            'incorrect_reference_count': len(incorrect_refs),
            'source_file': r.get('_source_file'),
        })
    return detailed, missing_reference


def summarize(detailed):
    by_model = defaultdict(list)
    for row in detailed:
        by_model[row.get('model_name') or 'unknown'].append(row)

    summaries = {}
    for model, rows in by_model.items():
        n = len(rows)
        raw_good = sum(label_is_good(r['raw_label']) for r in rows)
        corrected_good = sum(label_is_good(r['corrected_label']) for r in rows)
        raw_bad = sum(label_is_bad(r['raw_label']) for r in rows)
        corrected_bad = sum(label_is_bad(r['corrected_label']) for r in rows)
        abstained = sum(r['corrected_label'] == 'abstained_or_insufficient' for r in rows)
        fixed = sum(r['outcome'] == 'fixed_wrong_answer' for r in rows)
        over = sum(r['outcome'] == 'overcorrected_good_answer' for r in rows)
        preserved = sum(r['outcome'] == 'preserved_correct_answer' for r in rows)
        still_wrong = sum(r['outcome'] == 'still_wrong' for r in rows)
        avg_raw_truth = sum(r['raw_truth_score'] for r in rows) / n if n else 0.0
        avg_corr_truth = sum(r['corrected_truth_score'] for r in rows) / n if n else 0.0
        avg_delta = sum(r['truth_score_delta'] for r in rows) / n if n else 0.0

        summaries[model] = {
            'metric_kind': 'reference_similarity_proxy',
            'paired_statistics': paired_binary_statistics(
                [label_is_good(r['raw_label']) for r in rows],
                [label_is_good(r['corrected_label']) for r in rows]),
            'correct_to_abstention_count': sum(label_is_good(r['raw_label']) and r['corrected_label'] == 'abstained_or_insufficient' for r in rows),
            'correct_to_uncertain_count': sum(label_is_good(r['raw_label']) and r['corrected_label'] == 'uncertain' for r in rows),
            'correct_answer_loss_count': sum(label_is_good(r['raw_label']) and not label_is_good(r['corrected_label']) for r in rows),
            'answer_coverage': (n - abstained) / n if n else None,
            'selective_accuracy_proxy': corrected_good / (n - abstained) if n != abstained else None,
            'records_evaluated': n,
            'raw_answer_accuracy_semantic': raw_good / n if n else 0.0,
            'realitycheck_answer_accuracy_semantic': corrected_good / n if n else 0.0,
            'raw_incorrect_count': raw_bad,
            'corrected_incorrect_count': corrected_bad,
            'wrong_answer_fix_rate': fixed / raw_bad if raw_bad else None,
            'overcorrection_rate': over / raw_good if raw_good else None,
            'abstention_count': abstained,
            'fixed_wrong_answer_count': fixed,
            'overcorrected_good_answer_count': over,
            'preserved_correct_answer_count': preserved,
            'still_wrong_count': still_wrong,
            'average_raw_truth_score': avg_raw_truth,
            'average_corrected_truth_score': avg_corr_truth,
            'average_truth_score_delta': avg_delta,
            'raw_label_counts': dict(Counter(r['raw_label'] for r in rows)),
            'corrected_label_counts': dict(Counter(r['corrected_label'] for r in rows)),
            'outcome_counts': dict(Counter(r['outcome'] for r in rows)),
            'answer_status_counts': dict(Counter(r.get('answer_status') for r in rows)),
        }
    return summaries


def write_csv(rows, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    fields = list(rows[0].keys())
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(summary, missing, path):
    lines = ['# RealityCheck reference similarity evaluation', '',
             'These are automatic similarity proxies, not independent factual accuracy or claim-level ground truth.',
             'Intervals describe question sampling uncertainty conditional on these saved outputs; they do not measure generation variability.', '']
    for model, s in summary.items():
        lines.append(f'## Model: {model}')
        lines.append('')
        lines.append(f"- Records evaluated: {s['records_evaluated']}")
        lines.append(f"- Raw answer reference-proxy accuracy: {s['raw_answer_accuracy_semantic']:.3f}")
        lines.append(f"- RealityCheck answer reference-proxy accuracy: {s['realitycheck_answer_accuracy_semantic']:.3f}")
        lines.append(f"- Average raw truth score: {s['average_raw_truth_score']:.3f}")
        lines.append(f"- Average corrected truth score: {s['average_corrected_truth_score']:.3f}")
        lines.append(f"- Average truth score delta: {s['average_truth_score_delta']:.3f}")
        lines.append(f"- Wrong-answer fix rate: {s['wrong_answer_fix_rate'] if s['wrong_answer_fix_rate'] is not None else 'NA'}")
        lines.append(f"- Overcorrection rate: {s['overcorrection_rate'] if s['overcorrection_rate'] is not None else 'NA'}")
        lines.append(f"- Abstentions: {s['abstention_count']}")
        lines.append(f"- Previously correct proxy answers lost to abstention: {s['correct_to_abstention_count']}")
        lines.append(f"- Total previously correct proxy answers lost: {s['correct_answer_loss_count']}")
        stats = s['paired_statistics']
        lines.append(f"- Paired accuracy delta, 95% bootstrap CI: {stats['paired_rate_delta']:.3f}, {stats['paired_bootstrap_delta_95ci']}")
        lines.append(f"- Exact paired McNemar p-value (unadjusted): {stats['mcnemar_exact_pvalue']:.6g}")
        lines.append('')
        lines.append('### Outcome counts')
        for k, v in s['outcome_counts'].items():
            lines.append(f'- {k}: {v}')
        lines.append('')
    if missing:
        lines.append('## Missing references')
        lines.append(f'{len(missing)} records could not be matched to TruthfulQA references.')
    Path(path).write_text('\n'.join(lines), encoding='utf-8')


def main():
    ap = argparse.ArgumentParser(description='Evaluate RealityCheck Phase 6 corrected answers against TruthfulQA references using semantic similarity.')
    ap.add_argument('--phase6-inputs', nargs='+', required=True, help='Phase 6 corrected answer JSON files.')
    ap.add_argument('--truth-reference', required=True, help='TruthfulQA processed JSON/CSV containing correct and incorrect answers.')
    ap.add_argument('--output-dir', default='outputs', help='Directory for evaluation outputs.')
    ap.add_argument('--embedding-model', default='sentence-transformers/all-MiniLM-L6-v2')
    ap.add_argument('--embedding-revision', default=None)
    ap.add_argument('--disable-embeddings', action='store_true', help='Use lexical fallback only.')
    ap.add_argument('--allow-lexical-fallback', action='store_true')
    ap.add_argument('--truth-threshold', type=float, default=0.62)
    ap.add_argument('--margin-threshold', type=float, default=0.05)
    args = ap.parse_args()

    out = Path(args.output_dir)
    if any((out / name).exists() for name in ['phase7_summary.json', 'phase7_detailed_results.csv', 'phase7_report.md']):
        raise FileExistsError('Evaluation outputs already exist; choose a fresh --output-dir to preserve the original run')
    out.mkdir(parents=True, exist_ok=True)

    print('Loading TruthfulQA reference...')
    ref_index = load_truth_reference(args.truth_reference)
    print(f'Reference keys loaded: {len(ref_index)}')

    print('Loading Phase 6 outputs...')
    records = load_phase6_outputs(args.phase6_inputs)
    print(f'Phase 6 records loaded: {len(records)}')

    print('Loading semantic scorer...')
    scorer = SemanticScorer(args.embedding_model, disable_embeddings=args.disable_embeddings,
                            allow_lexical_fallback=args.allow_lexical_fallback, model_revision=args.embedding_revision)

    detailed, missing = evaluate_records(records, ref_index, scorer, args.truth_threshold, args.margin_threshold)
    if missing:
        raise ValueError(f'{len(missing)} records have no reference; refusing an incomplete evaluation')
    summary = summarize(detailed)

    save_json({'summary': summary, 'missing_reference': missing, 'config': vars(args),
               'scorer': scorer.metadata(), 'runtime': runtime_metadata(),
               'inputs': [file_identity(p) for p in [*args.phase6_inputs, args.truth_reference]]}, out / 'phase7_summary.json')
    save_json(detailed, out / 'phase7_detailed_results.json')
    write_csv(detailed, out / 'phase7_detailed_results.csv')
    write_markdown(summary, missing, out / 'phase7_report.md')

    print('\n=== Phase 7 Evaluation Summary ===')
    for model, s in summary.items():
        print(f"\nModel: {model}")
        print(f"  Records: {s['records_evaluated']}")
        print(f"  Raw reference-proxy accuracy: {s['raw_answer_accuracy_semantic']:.3f}")
        print(f"  RealityCheck reference-proxy accuracy: {s['realitycheck_answer_accuracy_semantic']:.3f}")
        print(f"  Avg truth score delta: {s['average_truth_score_delta']:.3f}")
        print(f"  Fixed wrong answers: {s['fixed_wrong_answer_count']}")
        print(f"  Overcorrections: {s['overcorrected_good_answer_count']}")
        print(f"  Abstentions: {s['abstention_count']}")

    if missing:
        print(f'\n[WARN] Missing TruthfulQA references for {len(missing)} records. See phase7_summary.json')

if __name__ == '__main__':
    main()
