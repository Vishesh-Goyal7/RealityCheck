"""Reserve unseen examples before further development; group HaluEval pairs."""
import argparse
import json
import random
from pathlib import Path

from provenance import file_identity


def repair_text_duplicates(rows, benchmark, split):
    groups = {}
    field = 'question' if benchmark == 'halueval' else 'claim'
    for i, row in enumerate(rows):
        rid = i if benchmark == 'halueval' else str(row['id'])
        groups.setdefault(' '.join(row[field].lower().split()), []).append(rid)
    development, heldout = set(split['development_ids']), set(split['heldout_ids'])
    cross = [ids for ids in groups.values() if set(ids) & development and set(ids) & heldout]
    moved = set()
    for ids in cross:
        moved.update(set(ids) & heldout)
        development.update(ids)
        heldout.difference_update(ids)
    return dict(split, development_ids=sorted(development), heldout_ids=sorted(heldout),
                duplicate_text_groups_repaired=len(cross), moved_to_development_ids=sorted(moved),
                grouping_policy='Normalized identical question/claim text cannot cross partitions; inspected and cross-partition duplicates are assigned to development.')


def cross_partition_duplicates(rows, benchmark, split):
    return repair_text_duplicates(rows, benchmark, split)['duplicate_text_groups_repaired']


def reserve(input_path, benchmark, pilot_path, seed=20261123):
    rows = [json.loads(line) for line in Path(input_path).read_text().splitlines() if line.strip()]
    pilot = json.loads(Path(pilot_path).read_text())
    rng = random.Random(seed)
    if benchmark == 'halueval':
        examined = {int(r['pair_id']) for r in pilot}
        groups = {'question_groups': list(range(len(rows)))}
    else:
        examined = {str(r['id']) for r in pilot}
        groups = {label: [str(r['id']) for r in rows if r['label'] == label]
                  for label in ['SUPPORTS', 'REFUTES', 'NOT ENOUGH INFO']}
    development, heldout = set(examined), set()
    for ids in groups.values():
        pool = [i for i in ids if i not in examined]
        rng.shuffle(pool)
        count = max(1, int(len(pool) * .2))
        heldout.update(pool[:count])
        development.update(pool[count:])
    assert not development & heldout
    assert examined <= development
    return {'benchmark': benchmark, 'input': file_identity(input_path),
            'examined_pilot': file_identity(pilot_path), 'seed': seed,
            'split_unit': 'question_group' if benchmark == 'halueval' else 'claim',
            'development_ids': sorted(development), 'heldout_ids': sorted(heldout),
            'previously_examined_ids': sorted(examined),
            'policy': 'All examined pilots are development data. Do not tune using held-out outcomes. Freeze candidate, evaluation protocol and sample-size justification before opening held-out evaluation.',
            'truthfulqa_policy': 'Development only: benchmark-specific seeds and rules were built for this dataset.'}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', required=True)
    ap.add_argument('--benchmark', choices=['fever','halueval'], required=True)
    ap.add_argument('--pilot-results', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--repair-existing', default=None)
    args = ap.parse_args()
    if args.repair_existing:
        previous = json.loads(Path(args.repair_existing).read_text())
        if previous['input']['sha256'] != file_identity(args.input)['sha256']:
            raise ValueError('Input differs from frozen split')
        rows = [json.loads(line) for line in Path(args.input).read_text().splitlines() if line.strip()]
        result = repair_text_duplicates(rows,args.benchmark,previous)
        result['supersedes_split'] = file_identity(args.repair_existing)
    else:
        result = reserve(args.input,args.benchmark,args.pilot_results)
    out = Path(args.output)
    with out.open('x') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
    print(args.benchmark,'development:',len(result['development_ids']),'held out:',len(result['heldout_ids']))
