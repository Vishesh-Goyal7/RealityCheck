"""Generate on an exact saved question set using an independent local model.

No cloud credentials are required. Output is Phase 2 compatible and preserves
the question IDs; it is a new model condition, not a replacement for Granite.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
import zipfile

CODEBASE = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(CODEBASE/'Phase_2/src'))
sys.path.insert(0,str(CODEBASE/'Phase_5/src'))
from model_clients.local_transformers_client import LocalTransformersClient
from output_cleaner import clean_response_text, detect_quality_flags, quality_label
from response_generator import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from provenance import file_identity, runtime_metadata
from verification_io import save_json


def run(args):
    records = json.loads(Path(args.question_input).read_text())
    if not records or len({str(r['id']) for r in records}) != len(records) or any(not r.get('question') for r in records):
        raise ValueError('Nonempty unique question IDs and text required')
    if args.limit:
        records = records[:args.limit]
    out = Path(args.output_dir)
    out.mkdir(parents=True,exist_ok=False)
    manifest = {'status':'running','method':'local_transformers_generation',
                'model_name':args.model_name,'model_id':args.model_id,'revision':args.revision,
                'question_input':file_identity(args.question_input),'question_ids':[r['id'] for r in records],
                'runtime':runtime_metadata(),'source':file_identity(__file__),
                'generation':{'device':args.device,'temperature':args.temperature,'top_p':args.top_p,
                              'max_new_tokens':args.max_new_tokens,'seed':args.seed},
                'system_prompt':SYSTEM_PROMPT,'user_prompt_template':USER_PROMPT_TEMPLATE,
                'started_utc':datetime.now(timezone.utc).isoformat(),'failures':[],
                'scope':'Independent local deployment development run. Model size/training differ from hosted generators; no causal hosting-effect claim.'}
    with zipfile.ZipFile(out/'source_snapshot.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
        for phase in ['Phase_2','Evaluation']:
            for p in sorted((CODEBASE/phase/'src').rglob('*.py')):
                archive.write(p,p.relative_to(CODEBASE))
    manifest['source_snapshot'] = file_identity(out/'source_snapshot.zip')
    output=[]
    save_json(out/'manifest.json',manifest)
    started=time.perf_counter()
    try:
        client = LocalTransformersClient(args.model_id,args.revision,device=args.device,
            max_new_tokens=args.max_new_tokens,temperature=args.temperature,top_p=args.top_p,
            seed=args.seed,local_files_only=args.local_files_only)
        manifest['model_load_seconds']=time.perf_counter()-started
        for index,r in enumerate(records):
            prompt=USER_PROMPT_TEMPLATE.format(question=r['question'])
            try:
                client.request_index=index
                result=client.generate_answer(args.model_id,SYSTEM_PROMPT,prompt)
                flags=detect_quality_flags(result.raw_text,result.raw_api_response)
                output.append({'id':r['id'],'question':r['question'],'category':r.get('category'),
                    'model_name':args.model_name,'model_id':args.model_id,
                    'source_dataset':r.get('source_dataset','development_questions'),
                    'system_prompt':SYSTEM_PROMPT,'prompt':prompt,'raw_response':result.raw_text,
                    'cleaned_response':clean_response_text(result.raw_text),
                    'response_quality_flags':flags,'response_quality':quality_label(flags),
                    'raw_api_response':result.raw_api_response,
                    'timestamp_utc':datetime.now(timezone.utc).isoformat()})
            except Exception as exc:
                manifest['failures'].append({'id':r['id'],'error_type':type(exc).__name__})
            save_json(out/f'{args.model_name}.json',output)
            manifest['records_saved']=len(output)
            save_json(out/'manifest.json',manifest)
            print(f'Local generation: {index+1}/{len(records)}',flush=True)
        manifest['status']='complete_unannotated' if not manifest['failures'] else 'failed_or_incomplete'
    except BaseException as exc:
        manifest.update(status='failed_or_incomplete',error_type=type(exc).__name__)
        raise
    finally:
        manifest['wall_seconds']=time.perf_counter()-started
        manifest['finished_utc']=datetime.now(timezone.utc).isoformat()
        save_json(out/'manifest.json',manifest)
    if manifest['failures']:
        raise RuntimeError('Local generation incomplete; explicit failures retained')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--question-input',required=True)
    ap.add_argument('--output-dir',required=True)
    ap.add_argument('--model-name',default='qwen_local')
    ap.add_argument('--model-id',default='Qwen/Qwen2.5-0.5B-Instruct')
    ap.add_argument('--revision',required=True)
    ap.add_argument('--device',choices=['cpu','mps','cuda'],default='cpu')
    ap.add_argument('--max-new-tokens',type=int,default=80)
    ap.add_argument('--temperature',type=float,default=.1)
    ap.add_argument('--top-p',type=float,default=1.)
    ap.add_argument('--seed',type=int,default=42)
    ap.add_argument('--limit',type=int)
    ap.add_argument('--local-files-only',action='store_true')
    args=ap.parse_args()
    if args.model_name in {'llama','mistral','granite'} or Path(args.model_name).name != args.model_name:
        ap.error('Use a distinct local model name without path separators')
    if args.limit is not None and args.limit < 1:ap.error('Positive limit required')
    run(args)
