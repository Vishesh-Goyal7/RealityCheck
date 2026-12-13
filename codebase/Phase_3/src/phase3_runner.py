"""Phase 3 sentence-unit extraction with explicit general/legacy checkability."""
import argparse
import json
from pathlib import Path

from claim_extractor import extract_claims


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True)
    parser.add_argument('--output',required=True)
    parser.add_argument('--checkability-policy',choices=['legacy','generic'],default='legacy')
    args=parser.parse_args(argv)
    source,target=Path(args.input),Path(args.output)
    if source.resolve() == target.resolve() or target.exists():
        raise FileExistsError('Refusing to overwrite input or existing Phase 3 output')
    records=json.loads(source.read_text())
    if not isinstance(records,list) or len({(r.get('model_name'),str(r.get('id'))) for r in records}) != len(records):
        raise ValueError('Unique model/question record list required')
    output=extract_claims(records,checkability_policy=args.checkability_policy)
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('x',encoding='utf-8') as handle:
        json.dump(output,handle,ensure_ascii=False,indent=2);handle.write('\n')
    print(f'Saved {len(output)} records to {target}')


if __name__=='__main__':main()
