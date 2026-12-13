"""Prepare a seed-free retrieval/correction track, separate from supplied-context detection.

Published answers are inputs, not outputs of a newly claimed generator. Supplied
knowledge and published labels stay outside all pipeline inputs. Independent
replacement and whole-answer review is still necessary for correction outcomes.
"""
import argparse
import hashlib
import json
from pathlib import Path

from prepare_revision_splits import cross_partition_duplicates
from run_external_benchmark import sample_tasks
from provenance import file_identity


def prepare(input_path, split_path, output_dir, *, sample_size=20, seed=42):
    rows=[json.loads(line) for line in Path(input_path).read_text().splitlines() if line.strip()]
    split=json.loads(Path(split_path).read_text())
    if split['benchmark']!='halueval' or split['input']['sha256']!=file_identity(input_path)['sha256']:
        raise ValueError('Frozen HaluEval input/split mismatch')
    if cross_partition_duplicates(rows,'halueval',split):
        raise ValueError('Identical question groups cross partitions')
    if sample_size<1:raise ValueError('Positive number of question groups required')
    tasks=sample_tasks(rows,'halueval',sample_size,seed,allowed_ids=set(split['development_ids']))
    records,keys=[],[]
    for task in tasks:
        rid='halueval_'+hashlib.sha256(task['id'].encode()).hexdigest()[:24]
        records.append({'id':rid,'question':task['question'],'model_name':'halueval_supplied',
            'model_id':None,'source_dataset':'HaluEval_QA_development',
            'raw_response':task['claim'],'cleaned_response':task['claim'],
            'raw_api_response':{'backend':'dataset_supplied_answer_no_new_generation'},
            'response_quality':'not_assessed','response_quality_flags':[]})
        keys.append({'id':rid,'source_id':task['id'],'pair_id':task['pair_id'],'published_label':task['gold']})
    out=Path(output_dir);out.mkdir(parents=True,exist_ok=False)
    (out/'benchmark_answers.json').write_text(json.dumps(records,indent=2)+'\n')
    (out/'published_labels_PRIVATE.json').write_text(json.dumps(keys,indent=2)+'\n')
    (out/'manifest.json').write_text(json.dumps({'status':'prepared_not_evaluated',
        'task':'retrieval_and_correction_from_published_answers','partition':'development',
        'input':file_identity(input_path),'split':file_identity(split_path),'source':file_identity(__file__),
        'question_groups':sample_size,'records':len(records),'seed':seed,
        'no_supplied_knowledge_in_pipeline':True,'no_published_labels_in_pipeline':True,
        'generation_identity':'Dataset-provided answers; do not attribute them to a new Llama/Mistral/local generation.',
        'evaluation':'Run generic Phase 3, seed-free Phase 4, explicit verifier variant and template-free synthesis, then independently review corrections.'},indent=2)+'\n')
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',required=True)
    ap.add_argument('--split-manifest',required=True)
    ap.add_argument('--output-dir',required=True)
    ap.add_argument('--sample-size',type=int,default=20)
    ap.add_argument('--seed',type=int,default=42)
    args=ap.parse_args();print(prepare(args.input,args.split_manifest,args.output_dir,sample_size=args.sample_size,seed=args.seed))
