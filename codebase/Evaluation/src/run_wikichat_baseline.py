"""Isolated adapter to the pinned WikiChat v1 author implementation.

This requires an independently configured upstream environment and reachable
ColBERT retrieval endpoint. It does not approximate WikiChat with simple RAG.
No LLM/retriever service is installed or launched automatically.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from provenance import file_identity, runtime_metadata

UPSTREAM_COMMIT = '7d8069956534a26b6e1ecd1abf2462b3da307470'
PUBLIC_ARGS = {'engine','colbert_endpoint','max_tokens','temperature','top_p','evi_num','retrieval_num'}


def verify_checkout(root):
    root=Path(root).resolve()
    commit=subprocess.run(['git','rev-parse','HEAD'],cwd=root,check=True,capture_output=True,text=True).stdout.strip()
    if commit != UPSTREAM_COMMIT:
        raise ValueError('WikiChat checkout must match the pinned v1 author commit')
    changed=subprocess.run(['git','diff','--name-only',UPSTREAM_COMMIT],cwd=root,check=True,capture_output=True,text=True).stdout.splitlines()
    if any(p != 'llm_config.yaml' for p in changed):
        raise ValueError('Upstream code/prompts changed; this adapter requires unmodified author implementation')
    for path in ['pipelines/chatbot.py','pipelines/pipeline_arguments.py','llm_config.yaml']:
        if not (root/path).is_file():
            raise ValueError('Incomplete upstream checkout')
    # Config contents can contain credentials; record only its checksum.
    return {'upstream_commit':commit,'configuration':file_identity(root/'llm_config.yaml'),
            'code':[file_identity(p) for directory in ['pipelines','llm'] for p in sorted((root/directory).rglob('*'))
                    if p.is_file() and p.suffix in {'.py','.prompt'}],
            'repository':'https://github.com/stanford-oval/WikiChat'}


def validate_public_args(config):
    if set(config)-PUBLIC_ARGS or not {'engine','colbert_endpoint'} <= set(config):
        raise ValueError('Provide only documented public pipeline arguments; no credentials in this JSON')
    if not isinstance(config['engine'],str) or not config['engine'].strip():
        raise ValueError('An explicit upstream engine is required')
    from urllib.parse import urlsplit
    endpoint=urlsplit(config['colbert_endpoint'])
    if endpoint.scheme not in {'http','https'} or not endpoint.hostname or endpoint.username or endpoint.password or endpoint.query:
        raise ValueError('Retriever endpoint must be an HTTP(S) URL without embedded credentials or query parameters')
    return config


def invoke_worker(upstream_python, upstream_root, question, config, timeout=600):
    worker=Path(__file__).with_name('wikichat_v1_worker.py')
    payload={'question':question,'config':validate_public_args(config)}
    result=subprocess.run([str(upstream_python),str(worker)],cwd=upstream_root,input=json.dumps(payload),
                          capture_output=True,text=True,timeout=timeout)
    try:
        reply=json.loads(result.stdout)
    except (ValueError,TypeError) as exc:
        raise RuntimeError('WikiChat worker returned no valid JSON; provider stderr is not copied into public results') from exc
    if result.returncode or reply.get('status') != 'complete' or not reply.get('answer','').strip():
        raise RuntimeError(f'WikiChat author worker failed: {reply.get("error_type","unknown")}')
    return reply


def run(args):
    config=validate_public_args(json.loads(Path(args.pipeline_config).read_text()))
    identity=verify_checkout(args.upstream_root)
    if args.check_only:
        print(json.dumps({'status':'checkout_validated_only','identity':identity,
                          'remaining':'Dependency, model-resource mapping and retrieval service must be validated in the upstream environment.'},indent=2))
        return
    records=json.loads(Path(args.phase2_input).read_text())
    if not records or len({(r['model_name'],str(r['id'])) for r in records}) != len(records):
        raise ValueError('Nonempty unique raw model/question records required')
    if any(r['model_id'] != args.generator_model_id for r in records):
        raise ValueError('Declared upstream generator must match every saved raw model ID')
    out=Path(args.output_dir)
    out.mkdir(parents=True,exist_ok=False)
    manifest={'status':'running','method':'wikichat_v1_author_early_combine_with_refinement',
              'upstream':identity,'public_pipeline_args':config,'generator_model_id':args.generator_model_id,
              'model_identity_note':'Declared ID must also be audited against upstream engine mapping and provider responses before final comparison.',
              'input':file_identity(args.phase2_input),'source':file_identity(__file__),
              'worker_source':file_identity(Path(__file__).with_name('wikichat_v1_worker.py')),
              'runtime':runtime_metadata(),'failures':[],
              'limitations':'External author environment required; native prompts/stage budgets differ from RealityCheck. Actual engine mapping, corpus date and native retries/caching must be audited. No direct cost-equivalence claim.'}
    answers,trace=[],[]
    def save():
        for name,data in [('manifest.json',manifest),('answers.json',answers),('trace.json',trace)]:
            (out/name).write_text(json.dumps(data,indent=2)+'\n')
    save()
    try:
        for r in records:
            started=time.perf_counter()
            try:
                reply=invoke_worker(args.upstream_python,args.upstream_root,r['question'],config,args.timeout)
                answers.append({'id':r['id'],'question':r['question'],'model_name':r['model_name'],
                    'model_id':r['model_id'],'llm_original_answer':r['cleaned_response'],
                    'realitycheck_corrected_answer':reply['answer'],'answer_status':'wikichat_unjudged'})
                trace.append({'id':r['id'],'wall_seconds':time.perf_counter()-started,'author_trace':reply})
            except Exception as exc:
                manifest['failures'].append({'id':r['id'],'error_type':type(exc).__name__,
                                              'wall_seconds':time.perf_counter()-started})
            save()
        manifest['status']='complete_unannotated' if not manifest['failures'] else 'failed_or_incomplete'
    except BaseException as exc:
        manifest.update(status='failed_or_incomplete',error_type=type(exc).__name__)
        raise
    finally:save()
    if manifest['failures']:
        raise RuntimeError('Incomplete WikiChat baseline; failures retained, not silently omitted from comparison')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--upstream-root',required=True)
    ap.add_argument('--upstream-python',required=True)
    ap.add_argument('--pipeline-config',required=True)
    ap.add_argument('--phase2-input',required=True)
    ap.add_argument('--generator-model-id',required=True)
    ap.add_argument('--output-dir',required=True)
    ap.add_argument('--timeout',type=float,default=600)
    ap.add_argument('--check-only',action='store_true')
    args=ap.parse_args()
    if args.timeout <= 0:ap.error('Positive timeout required')
    run(args)
