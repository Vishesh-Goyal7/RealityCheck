"""Durable opt-in repair experiment on saved development verification outputs.

One proposal and at most one verification per contradicted unit. The maximum
request budget covers both stages. Existing Phase 6 defaults are unchanged.
"""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import sys
import time
import zipfile

CODEBASE=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(CODEBASE/'Phase_5/src'))
sys.path.insert(0,str(CODEBASE/'Phase_6/src'))
from checkpoint import RequestCheckpoint, fingerprint, run_lock
from grounded_verifier import GroundedClaimVerifier
from grounded_repairer import GroundedRepairer, REPAIR_SYSTEM
from answer_synthesizer import synthesize_record
from verification_io import save_json
from provenance import file_identity,runtime_metadata


def run(args):
    source=Path(args.phase5_input)
    if not args.development_only:
        raise ValueError('Exploratory repair runs require explicit development-only scope')
    date.fromisoformat(args.reference_date)
    for name in ['manifest.json','grounded_run_manifest.json','run_manifest.json']:
        metadata=source.parent/name
        if metadata.exists():
            value=json.loads(metadata.read_text())
            if value.get('partition') in {'heldout','held_out','test'}:
                raise ValueError('Exploratory repair must not open held-out data')
    records=json.loads(source.read_text())
    if not records or len({(r['model_name'],str(r['id'])) for r in records}) != len(records):
        raise ValueError('Nonempty unique model/question records required')
    if any('verification_results' not in r for r in records):
        raise ValueError('Phase 5 verification records required')
    for r in records:
        ids=[u.get('claim_id') for u in r['verification_results']]
        if any(not cid for cid in ids) or len(ids) != len(set(ids)):
            raise ValueError('Missing or duplicate verification claim ID')
    out=Path(args.output_dir)
    out.mkdir(parents=True,exist_ok=True)
    if not args.resume and any(out.iterdir()):
        raise FileExistsError('Use a new repair output directory')
    with run_lock(out/'.run.lock'):
        verifier=GroundedClaimVerifier(model_name=args.model,max_calls=args.max_calls)
        source_files=[p for phase in ['Phase_2','Phase_5','Phase_6','Evaluation']
                      for p in sorted((CODEBASE/phase/'src').rglob('*.py'))]
        identity={'input':file_identity(source),'sources':[file_identity(p) for p in source_files],
                  'runtime':runtime_metadata(),'model_id':verifier.model_id,
                  'client_config':verifier.client_config,'max_calls':args.max_calls,
                  'method':'grounded_propose_then_verify','proposal_system':REPAIR_SYSTEM,
                  'reference_date':args.reference_date}
        cp=RequestCheckpoint(out/'request_checkpoint.sqlite',identity,resume=args.resume)
        verifier.checkpoint=cp
        verifier.calls_made=cp.attempts
        repairer=GroundedRepairer(verifier,cp,args.max_calls,reference_date=args.reference_date)
        manifest_path=out/'manifest.json'
        if args.resume:
            manifest=json.loads(manifest_path.read_text())
            if manifest['source_archive']['sha256'] != file_identity(out/'source_snapshot.zip')['sha256']:
                cp.close();raise ValueError('Source archive changed')
        else:
            with zipfile.ZipFile(out/'source_snapshot.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
                for p in source_files:archive.write(p,p.relative_to(CODEBASE))
            manifest={'identity':identity,'source_archive':file_identity(out/'source_snapshot.zip'),'sessions':[]}
        manifest['status']='running'
        save_json(manifest_path,manifest)
        output=[];start=time.perf_counter()
        try:
            for record in records:
                key=fingerprint(record)
                result=cp.record(key)
                if result is None:
                    result=synthesize_record(record,enable_templates=False,repairer=repairer)
                    cp.save_record(key,result)
                output.append(result)
                save_json(out/'corrected_answers.json',output)
            manifest['status']='complete_unannotated_development_only'
            manifest['output']=file_identity(out/'corrected_answers.json')
        except BaseException as exc:
            manifest.update(status='failed_or_interrupted',error_type=type(exc).__name__)
            raise
        finally:
            manifest['checkpoint']=cp.summary()
            manifest['sessions'].append({'resume':args.resume,'wall_seconds':time.perf_counter()-start})
            save_json(manifest_path,manifest);cp.close()
    print('Repair experiment saved:',out)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--phase5-input',required=True)
    ap.add_argument('--output-dir',required=True)
    ap.add_argument('--model',choices=['llama','mistral'],default='llama')
    ap.add_argument('--max-calls',type=int,default=20)
    ap.add_argument('--resume',action='store_true')
    ap.add_argument('--development-only',action='store_true',required=True)
    ap.add_argument('--reference-date',required=True)
    args=ap.parse_args()
    if args.max_calls < 0:ap.error('Nonnegative call budget required')
    run(args)
