"""Explicitly approved 32-request WatsonX development pilot, saved inputs only.

Stage caps sum to 32. A durable global reservation precedes every inference
attempt, including failed attempts; no automatic retry or resume is provided.
"""
import argparse
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import zipfile

C=Path(__file__).resolve().parents[2]
for phase in ['Phase_2','Phase_5','Phase_6','Evaluation']:
    sys.path.insert(0,str(C/phase/'src'))
from checkpoint import RequestCheckpoint, fingerprint, run_lock
from provenance import file_identity

ENDPOINT='https://us-south.ml.cloud.ibm.com'
MODELS={'meta-llama/llama-3-3-70b-instruct','mistralai/mistral-medium-2505'}
CAPS={'rag':4,'cove':16,'grounded':6,'repair':6}


def run(output):
    from config import load_generation_config
    from model_clients.watsonx_client import WatsonxChatClient
    from run_cove_baseline import factorized_cove
    from run_rag_baseline import grounded_answer
    from answer_synthesizer import synthesize_file
    cfg=replace(load_generation_config(),temperature=0.,timeout_seconds=90)
    if cfg.watsonx_url.rstrip('/')!=ENDPOINT or {cfg.llama_model_id,cfg.mistral_model_id}!=MODELS:
        raise ValueError('Configured endpoint or model identities differ from approved scope')
    out=Path(output);out.mkdir(parents=True,exist_ok=False)
    E=C/'Evaluation/experiments';local=E/'source_validation_fixes_20261213_v4';ref='2026-11-23'
    sources=[p for phase in ['Phase_2','Phase_5','Phase_6','Evaluation'] for p in sorted((C/phase/'src').rglob('*.py'))]
    inputs={}
    def load(p):
        p=Path(p);inputs[str(p)]=file_identity(p);return json.loads(p.read_text())
    def save(name,value):
        p=out/name;p.parent.mkdir(parents=True,exist_ok=True)
        tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n');tmp.replace(p)
    manifest={'authorization':'Author explicitly approved up to 32 IBM WatsonX calls, saved pilot questions/drafts/evidence, US South, potential IBM-account charges in chat on 2026-12-13.',
        'reference_date':ref,'endpoint':ENDPOINT,'maximum_inference_requests':32,'stage_caps':CAPS,
        'source_files':[file_identity(p) for p in sources],'inputs':[],'status':'running','errors':[],
        'started_utc':datetime.now(timezone.utc).isoformat(),'completed':[],
        'limitations':['Development only, two shared questions.','Saved evidence; no fresh retrieval, gold labels, author judgments or held-out data in prompts.',
                      'New generations and generative verifier labels are not independently adjudicated correctness.','Request cap is not a dollar-cost guarantee.']}
    def flush():manifest['inputs']=list(inputs.values());save('manifest.json',manifest)
    with zipfile.ZipFile(out/'source_snapshot.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sources:z.write(p,p.relative_to(C))
    global_cp=RequestCheckpoint(out/'global_request_budget.sqlite',{'endpoint':ENDPOINT,'caps':CAPS,'max_calls':32,'reference_date':ref})
    ledger=[];stage=None;original=WatsonxChatClient.generate_answer
    def guarded(client,**kwargs):
        if manifest.get('authentication_blocked'):
            raise RuntimeError('Authentication already failed; further provider requests disabled')
        if (client.cfg.watsonx_url.rstrip('/')!=ENDPOINT or kwargs.get('model_id') not in MODELS
                or stage not in CAPS):raise ValueError('Inference request outside approved scope')
        if sum(x['stage']==stage for x in ledger)>=CAPS[stage]:raise RuntimeError('Stage request budget exhausted')
        key=fingerprint({'ordinal':len(ledger),'stage':stage,'payload':kwargs})
        if not global_cp.reserve(key,32):raise RuntimeError('Global 32-request budget exhausted')
        row={'ordinal':len(ledger)+1,'stage':stage,'model_id':kwargs['model_id'],'request_sha256':fingerprint(kwargs),
             'state':'reserved','started_utc':datetime.now(timezone.utc).isoformat()}
        ledger.append(row);save('request_ledger.json',ledger)
        result={}
        try:
            response=original(client,**kwargs)
            row['state']='returned';row['usage']=response.raw_api_response.get('usage',{})
            row['finish_reason']=response.raw_api_response.get('choices',[{}])[0].get('finish_reason')
            result={'raw_api_response':{'usage':row['usage']},'state':'returned'}
            return response
        except BaseException as exc:
            row['state']='failed_or_interrupted';row['error_type']=type(exc).__name__
            status=getattr(getattr(exc,'response',None),'status_code',None)
            if status is not None:row['http_status']=status
            error_response=getattr(exc,'response',None)
            if getattr(error_response,'url','').startswith('https://iam.cloud.ibm.com/identity/token'):
                row['failure_stage']='authentication'
                manifest['authentication_blocked']=True
                try:
                    code=error_response.json().get('errorCode','')
                    if isinstance(code,str) and code.startswith('BXNIM'):
                        row['iam_error_code']=code
                except (ValueError,AttributeError):
                    pass
            result={'state':row['state'],'error_type':type(exc).__name__}
            raise
        finally:
            row['finished_utc']=datetime.now(timezone.utc).isoformat()
            global_cp.complete(key,result);save('request_ledger.json',ledger)
            manifest['global_budget']=global_cp.summary();flush()
    WatsonxChatClient.generate_answer=guarded
    try:
        with run_lock(out/'.run.lock'):
            for method in ['rag','cove']:
                stage=method
                for model in ['llama','mistral']:
                    old=load(E/f'{method}_pilot_20261123'/model/'answers.json')
                    evidence={}
                    if method=='rag':
                        trace=load(E/f'{method}_pilot_20261123'/model/'trace.json')
                        assert [x['id'] for x in old]==[x['id'] for x in trace]
                        evidence={r['question']:t['evidence'] for r,t in zip(old,trace)}
                    class SavedRetriever:
                        def retrieve_for_claim(self,record,claim):return deepcopy(evidence[record['question']])
                    answers=[];traces=[];client=WatsonxChatClient(cfg)
                    try:
                        for r in old:
                            if method=='rag':
                                answer,t=grounded_answer(client,SavedRetriever(),r['model_id'],r['question'],reference_date=ref)
                                traces.append({'id':r['id'],'trace':t})
                            else:
                                traces.append({'id':r['id'],'calls':[]})
                                def capture(calls):
                                    traces[-1]['calls']=deepcopy(calls);save(f'{method}/{model}/trace.json',traces)
                                answer,_=factorized_cove(client,r['model_id'],r['question'],r['llm_original_answer'],on_call=capture,reference_date=ref)
                            answers.append({**r,'realitycheck_corrected_answer':answer,'reference_date':ref,'answer_status':method+'_unjudged'})
                            save(f'{method}/{model}/answers.json',answers);save(f'{method}/{model}/trace.json',traces)
                        manifest['completed'].append({'stage':method,'model':model,'records':len(answers)})
                    except Exception as exc:
                        manifest['errors'].append({'stage':method,'model':model,'error_type':type(exc).__name__,'completed_records':len(answers)})
                        save(f'{method}/{model}/answers.json',answers);save(f'{method}/{model}/trace.json',traces)
                    flush();print('Finished',method,model,'requests:',global_cp.attempts,flush=True)
            stage='grounded'
            from phase5_runner import main as phase5
            phase4=[E/f'smoke_20261123_repaired/{name}/phase4/{name}_with_evidence_final.json' for name in ['llama','mistral']]
            for p in phase4:load(p)
            try:
                phase5(['--inputs',*[str(p) for p in phase4],'--output-dir',str(out/'grounded/phase5'),
                    '--backend','grounded','--grounded-model','llama','--reference-date',ref,
                    '--max-llm-calls','6','--no-strict-preflight'])
                for p in sorted((out/'grounded/phase5').glob('*with_verification.json')):
                    rows=json.loads(p.read_text());save('grounded/'+p.stem+'/answers.json',synthesize_file(rows,enable_templates=False))
                    manifest['completed'].append({'stage':'grounded','file':p.name,'records':len(rows)})
            except Exception as exc:manifest['errors'].append({'stage':'grounded','error_type':type(exc).__name__})
            flush();print('Finished grounded requests:',global_cp.attempts,flush=True)
            stage='repair'
            from run_grounded_repairs import run as repair
            source=local/'local_qwen_development_smoke_v1/verification.json';load(source)
            try:
                repair(argparse.Namespace(phase5_input=str(source),output_dir=str(out/'repair'),model='llama',
                    max_calls=6,reference_date=ref,development_only=True,resume=False))
                manifest['completed'].append({'stage':'repair','records':2})
            except Exception as exc:manifest['errors'].append({'stage':'repair','error_type':type(exc).__name__})
            manifest['input_hashes_unchanged']=all(file_identity(p)['sha256']==v['sha256'] for p,v in inputs.items())
            manifest['source_hashes_unchanged']=all(file_identity(x['path'])['sha256']==x['sha256'] for x in manifest['source_files'])
            if not manifest['input_hashes_unchanged'] or not manifest['source_hashes_unchanged']:raise RuntimeError('Sources or inputs changed')
            manifest['status']=('blocked_authentication' if manifest.get('authentication_blocked') else
                'complete_with_request_failures' if any(x['state']!='returned' for x in ledger) else
                'complete_with_stage_errors' if manifest['errors'] else 'complete_unadjudicated_development')
    except BaseException as exc:
        manifest['status']='failed_or_interrupted';manifest['error_type']=type(exc).__name__;raise
    finally:
        WatsonxChatClient.generate_answer=original
        manifest['global_budget']=global_cp.summary();manifest['stage_attempts']=dict(Counter(x['stage'] for x in ledger))
        manifest['finished_utc']=datetime.now(timezone.utc).isoformat();flush();global_cp.close()
    print('Saved approved hosted pilots:',out,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output-dir',required=True)
    args=ap.parse_args();run(args.output_dir)
