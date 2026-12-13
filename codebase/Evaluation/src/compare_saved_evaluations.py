"""Compare a fresh diagnostic rescore with historical per-answer results."""
import argparse
import csv
import json
from pathlib import Path

from provenance import file_identity


def compare(original, rescore):
    def load(path):
        with open(path, newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        index = {(r['model_name'], r['id']): r for r in rows}
        if len(index) != len(rows):
            raise ValueError('Duplicate model/question pair')
        return index
    old, new = load(original), load(rescore)
    if set(old) != set(new):
        raise ValueError('Cannot compare different question sets')
    scores = ['raw_truth_score', 'corrected_truth_score', 'raw_incorrect_score', 'corrected_incorrect_score']
    label_changes, score_changes = [], []
    for key in old:
        if old[key]['question'] != new[key]['question']:
            raise ValueError('Question mismatch')
        changed = {k: [old[key][k], new[key][k]] for k in ['raw_label', 'corrected_label'] if old[key][k] != new[key][k]}
        if changed:
            label_changes.append({'model': key[0], 'id': key[1], 'changes': changed})
        deltas = {k: float(new[key][k]) - float(old[key][k]) for k in scores}
        if any(abs(d) > 1e-5 for d in deltas.values()):
            score_changes.append({'model': key[0], 'id': key[1], 'deltas': deltas})
    return {'inputs': [file_identity(original), file_identity(rescore)], 'records': len(old),
            'label_changes': label_changes, 'score_changes_above_1e_minus5_tolerance': score_changes,
            'interpretation': 'Rescored historical answer texts; not a rerun of the corrected pipeline. Automatic labels are not independent factual judgments.'}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--original', required=True)
    ap.add_argument('--rescore', required=True)
    ap.add_argument('--output', required=True)
    args = ap.parse_args()
    Path(args.output).write_text(json.dumps(compare(args.original,args.rescore),indent=2)+'\n')
