"""Paired accuracy uncertainty with question groups as resampling units."""
from collections import defaultdict
import random


def compare_predictions(rows, candidate='nli_gated', baseline='full', seed=42, resamples=10000):
    if not rows or resamples < 100:
        raise ValueError('Nonempty results and at least 100 resamples required')
    groups = defaultdict(list)
    for r in rows:
        key = r.get('pair_id') or r['id']
        groups[key].append(r)
    sizes = {len(group) for group in groups.values()}
    if len(sizes) != 1:
        raise ValueError('This statistic requires complete, equally sized question groups')
    values = []
    for group in groups.values():
        a = sum(r['predictions'][candidate] == r['gold_label'] for r in group) / len(group)
        b = sum(r['predictions'][baseline] == r['gold_label'] for r in group) / len(group)
        values.append((a,b,a-b))
    rng = random.Random(seed)
    boots = sorted(sum(rng.choices([v[2] for v in values], k=len(values))) / len(values) for _ in range(resamples))
    return {'candidate': candidate, 'baseline': baseline, 'question_groups': len(values),
            'records': len(rows), 'candidate_accuracy': sum(v[0] for v in values)/len(values),
            'baseline_accuracy': sum(v[1] for v in values)/len(values),
            'paired_delta': sum(v[2] for v in values)/len(values),
            'paired_question_bootstrap_delta_95ci': [boots[int(.025*(resamples-1))], boots[int(.975*(resamples-1))]],
            'seed': seed, 'resamples': resamples,
            'interpretation': 'Development estimate; not confirmatory held-out evidence or repeated-generation variance.'}


if __name__ == '__main__':
    import argparse
    import json
    from pathlib import Path
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--candidate', default='nli_gated')
    ap.add_argument('--baselines', nargs='+', default=['full','nli_only','no_rules'])
    args = ap.parse_args()
    rows = json.loads(Path(args.input).read_text())
    results = [compare_predictions(rows,candidate=args.candidate,baseline=b) for b in args.baselines]
    with Path(args.output).open('x') as f:
        json.dump(results,f,indent=2)
        f.write('\n')
