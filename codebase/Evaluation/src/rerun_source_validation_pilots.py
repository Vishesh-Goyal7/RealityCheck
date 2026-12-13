"""Development-only rerun on saved questions/evidence, preserving all historical outputs.

Does not load the source-review judgments into inference, use held-out data,
relabel benchmarks, or interpret detector labels as correction success.
"""
import argparse
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import zipfile

C=Path(__file__).resolve().parents[2]
for phase in ['Phase_2','Phase_5','Phase_6','Evaluation']:
    sys.path.insert(0,str(C/phase/'src'))
from answer_synthesizer import synthesize_file
from provenance import file_identity


def run(out, hosted=False):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    E=C/'Evaluation/experiments'; ref='2026-11-23'; inputs={}
    def load(p):
        p=Path(p);inputs[str(p)]=file_identity(p)
        return json.loads(p.read_text())
    def save(name,value):
        p=out/name;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
    sources=[p for phase in ['Phase_2','Phase_5','Phase_6','Evaluation'] for p in sorted((C/phase/'src').rglob('*.py'))]
    manifest={'reference_date':ref,'scope':'development only; fixed saved questions, raw generations and retrieved evidence',
        'started_utc':datetime.now(timezone.utc).isoformat(),'source_files':[file_identity(p) for p in sources],
        'hosted_enabled':hosted,'max_baseline_calls':20,'max_grounded_calls':6,'max_repair_calls':6,
        'status':'running','inputs':[],'completed':[],'errors':[],'hosted_baseline_attempts':0,
        'limitations':['Not end-to-end regeneration or fresh retrieval.','Published labels retained; disputed-label agreement is not validated accuracy.',
                      'No review judgments used in inference. No held-out data. No independently adjudicated correction metrics.']}
    def flush():
        manifest['inputs']=list(inputs.values());save('manifest.json',manifest)
    flush()
    with zipfile.ZipFile(out/'source_snapshot.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sources:z.write(p,p.relative_to(C))
    try:
        # Pin local model and disable hub networking; inference is genuinely rerun.
        os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
        from claim_verifier import ClaimVerifier
        from nli_policy import choose_gated_nli
        from qa_context import declarative_hypothesis
        verifier=ClaimVerifier(reference_date=ref,nli_device='cpu')
        manifest['nli']=verifier.nli.metadata;flush()
        runs=sorted((E/'smoke_20261123_repaired').glob('*/seed_free_*/phase5/*with_verification.json'))
        runs+=sorted((E/'local_qwen_development_smoke_v1/phase5').glob('*with_verification.json'))
        transitions=[]; new_local=None
        for p in runs:
            old=load(p); key=str(p.parent.parent.relative_to(E)); result=[]
            for r in old:
                cfg=r['verification_config']
                for attr,value in [('enable_rules',cfg.get('rules_enabled',True)),('enable_aggregation',cfg.get('aggregation_enabled',True)),
                    ('verification_policy',cfg.get('verification_policy','legacy')),('claim_context',cfg.get('claim_context','legacy'))]:setattr(verifier,attr,value)
                for attr in ['support_threshold','contradiction_threshold','margin','max_chunks','min_evidence_score','alignment_support_threshold']:
                    if attr in cfg:setattr(verifier,attr,cfg[attr])
                clean={k:deepcopy(v) for k,v in r.items() if k not in ['verification_results','verification_config','verification_summary']}
                fresh=verifier.verify_record(clean);result.append(fresh)
                for a,b in zip(r['verification_results'],fresh['verification_results']):
                    transitions.append({'run':key,'id':r['id'],'claim_id':b['claim_id'],'old':a['verification_label'],'new':b['verification_label'],'flags':b['decision_flags']})
            templates=key.endswith('seed_free_full') or key.endswith('seed_free_no_aggregation')
            answers=synthesize_file(result,enable_templates=templates)
            save(key+'/verification.json',result);save(key+'/answers.json',answers)
            manifest['completed'].append({'kind':'local_nli_and_synthesis','run':key,'records':len(result),'abstained':sum(a['answer_abstained'] for a in answers),'repair_candidates':sum(a['repair_candidate_count'] for a in answers)})
            if 'local_qwen_development_smoke_v1' in key:new_local=out/key/'verification.json'
            flush();print('Completed',key,flush=True)
        save('claim_transitions.json',transitions)
        for benchmark in ['fever','halueval']:
            p=E/f'{benchmark}_pilot_20261123/detailed_results.json';old=load(p);rows=[]
            for r in old:
                ev=deepcopy(r['evidence']);ev['question']=r['question']
                verifier.verification_policy='legacy';verifier.claim_context='legacy';verifier.enable_aggregation=True;verifier.enable_rules=True
                full=verifier.verify_claim(ev);verifier.enable_rules=False;nr=verifier.verify_claim(ev)
                gated=choose_gated_nli(full['chunk_verifications'])
                temporal=full.get('temporal_decision',{})
                if temporal.get('attempted'):gated['label']=temporal['label']
                ctx=declarative_hypothesis(r['question'],r['claim']);contextual=gated
                if ctx['text']:
                    verifier.verification_policy='nli_gated';verifier.claim_context='declarative';verifier.enable_aggregation=False
                    contextual=verifier.verify_claim(ev);contextual['label']=contextual['verification_label']
                from run_external_benchmark import nli_only_label
                pred={'nli_only':nli_only_label(full),'full':full['verification_label'],'no_rules':nr['verification_label'],'nli_gated':gated['label'],'nli_contextual':contextual['label']}
                if benchmark=='halueval':pred={k:{'supported':'supported','contradicted':'hallucinated'}.get(v,'abstained') for k,v in pred.items()}
                rows.append({'id':r['id'],'pair_id':r['pair_id'],'question':r['question'],'claim':r['claim'],'gold_label':r['gold_label'],
                    'old_predictions':r['predictions'],'predictions':pred,'full':full,'no_rules':nr,'nli_gated':gated,'nli_contextual':contextual})
            save(benchmark+'/detailed_results.json',rows)
            save(benchmark+'/summary.json',{'metric_kind':'agreement_with_unchanged_published_labels_not_adjudicated_accuracy',
                'n':len(rows),'methods':{k:{'old_agreement_count':sum(x['old_predictions'][k]==x['gold_label'] for x in rows) if all(k in x['old_predictions'] for x in rows) else None,
                'new_agreement_count':sum(x['predictions'][k]==x['gold_label'] for x in rows),'prediction_counts':dict(Counter(x['predictions'][k] for x in rows))} for k in rows[0]['predictions']}})
            manifest['completed'].append({'kind':'transfer_local_nli','run':benchmark,'records':len(rows)});flush();print('Completed',benchmark,flush=True)
        # Synthesis-only comparison isolates the safety fix from hosted verdict changes.
        for p in sorted((E/'grounded_adapter_integration_v1/phase5').glob('*with_verification.json')):
            records=load(p);save('grounded_saved_verdicts/'+p.stem+'/answers.json',synthesize_file(records,enable_templates=False))
            manifest['completed'].append({'kind':'saved_grounded_verdict_synthesis_only','records':len(records)});flush()
        if hosted:
            from config import load_generation_config
            from model_clients.watsonx_client import WatsonxChatClient
            from run_cove_baseline import factorized_cove
            from run_rag_baseline import grounded_answer
            cfg=replace(load_generation_config(),temperature=0.,timeout_seconds=90)
            base_client=WatsonxChatClient(cfg)
            class Bounded:
                cfg=base_client.cfg
                def generate_answer(self,**kw):
                    if manifest['hosted_baseline_attempts']>=20:raise RuntimeError('Baseline budget exhausted')
                    manifest['hosted_baseline_attempts']+=1;flush()
                    return base_client.generate_answer(**kw)
            client=Bounded()
            manifest['baseline_generation']={k:getattr(cfg,k) for k in ['temperature','max_completion_tokens','top_p','timeout_seconds']};flush()
            for method in ['rag','cove']:
                for model in ['llama','mistral']:
                    old=load(E/f'{method}_pilot_20261123'/model/'answers.json')
                    traces=load(E/f'{method}_pilot_20261123'/model/'trace.json') if method=='rag' else []
                    evidence={r['question']:t['evidence'] for r,t in zip(old,traces)}
                    class FrozenRetriever:
                        def retrieve_for_claim(self,record,claim):return deepcopy(evidence[record['question']])
                    output=[];trace=[]
                    try:
                        for r in old:
                            if method=='rag':answer,t=grounded_answer(client,FrozenRetriever(),r['model_id'],r['question'],reference_date=ref)
                            else:answer,t=factorized_cove(client,r['model_id'],r['question'],r['llm_original_answer'],reference_date=ref)
                            output.append({**r,'realitycheck_corrected_answer':answer,'reference_date':ref,'answer_status':method+'_unjudged'})
                            trace.append({'id':r['id'],'trace':t});save(f'{method}/{model}/answers.json',output);save(f'{method}/{model}/trace.json',trace)
                        manifest['completed'].append({'kind':method+'_date_conditioned_fresh_generation_saved_evidence','model':model,'records':len(output)})
                    except Exception as exc:
                        manifest['errors'].append({'stage':method,'model':model,'error_type':type(exc).__name__,'completed_records':len(output)})
                    flush();print('Finished',method,model,flush=True)
            # Reuse production checkpoint runners for genuinely fresh dated verification and repair.
            from phase5_runner import main as phase5
            try:
                phase5(['--inputs',str(E/'smoke_20261123_repaired/llama/phase4/llama_with_evidence_final.json'),
                    '--output-dir',str(out/'grounded_fresh/phase5'),'--backend','grounded','--grounded-model','llama',
                    '--reference-date',ref,'--max-llm-calls','6','--no-strict-preflight'])
                p=out/'grounded_fresh/phase5/llama_with_verification.json'
                save('grounded_fresh/answers.json',synthesize_file(json.loads(p.read_text()),enable_templates=False))
                manifest['completed'].append({'kind':'grounded_fresh_dated','records':2})
            except Exception as exc:manifest['errors'].append({'stage':'grounded_fresh','error_type':type(exc).__name__})
            flush()
            from run_grounded_repairs import run as repair
            try:
                repair(argparse.Namespace(phase5_input=str(new_local),output_dir=str(out/'grounded_repair_fresh'),
                    model='llama',max_calls=6,reference_date=ref,development_only=True,resume=False))
                manifest['completed'].append({'kind':'grounded_repair_fresh','records':2})
            except Exception as exc:manifest['errors'].append({'stage':'grounded_repair_fresh','error_type':type(exc).__name__})
        manifest['input_hashes_unchanged']=all(file_identity(p)['sha256']==v['sha256'] for p,v in inputs.items())
        manifest['source_hashes_unchanged']=all(file_identity(v['path'])['sha256']==v['sha256'] for v in manifest['source_files'])
        if not manifest['input_hashes_unchanged'] or not manifest['source_hashes_unchanged']:raise RuntimeError('Inputs or sources changed mid-run')
        manifest['status']='complete_with_stage_errors' if manifest['errors'] else 'complete_unadjudicated_development'
    except BaseException as exc:
        manifest['status']='failed_or_interrupted';manifest['error_type']=type(exc).__name__;raise
    finally:
        manifest['finished_utc']=datetime.now(timezone.utc).isoformat();flush()
    print('Saved rerun:',out,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output-dir',required=True);ap.add_argument('--include-hosted',action='store_true')
    a=ap.parse_args();run(a.output_dir,a.include_hosted)
