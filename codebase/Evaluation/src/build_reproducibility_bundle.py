"""Build a local, hashed source/reproduction staging archive; never publishes.

Model weights, credentials, caches, databases and private annotation keys are
excluded. Result directories must be selected explicitly; no dataset is bundled
automatically and no third-party redistribution permission is asserted.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from provenance import file_identity,runtime_metadata

CODEBASE=Path(__file__).resolve().parents[2]
PROJECT=CODEBASE.parent
FORBIDDEN={'venv','.git','.env','__pycache__','evidence_cache','API_KEYS','node_modules'}
RESULT_SUFFIXES={'.json','.csv','.md','.txt','.png','.pdf','.svg','.zip'}


def allowed(path):
    return (not (set(path.parts)&FORBIDDEN) and not any(p.startswith('.') for p in path.parts)
            and 'private' not in path.name.lower() and path.suffix not in {'.sqlite','.db','.pyc'})


def build(output, result_dirs=(), *, project=PROJECT):
    project=Path(project).resolve()
    codebase=project/'codebase'
    selected=[]
    for phase in ['Phase_2','Phase_3','Phase_4','Phase_5','Phase_6','Evaluation']:
        selected.extend((codebase/phase/'src').rglob('*.py'))
    selected.extend((codebase/'Evaluation/tests').glob('test_*.py'))
    selected.extend((codebase/'Phase_1').glob('*.py'))
    selected.extend(codebase.glob('requirements*.txt'))
    selected.extend((codebase/'Evaluation').glob('requirements*.txt'))
    for p in [project/'README.md',codebase/'Evaluation/README.md',codebase/'Evaluation/REVISION_STATUS.md',
              codebase/'Evaluation/environment_snapshot.json']:
        if p.is_file():selected.append(p)
    for directory in result_dirs:
        directory=Path(directory).resolve()
        if not directory.is_relative_to(project):
            raise ValueError('Explicit results must be inside the project')
        selected.extend(p for p in directory.rglob('*') if p.is_file() and p.suffix in RESULT_SUFFIXES)
    files={}
    for p in selected:
        resolved=p.resolve()
        if not resolved.is_relative_to(project):
            raise ValueError('Symlink escapes the project')
        relative=resolved.relative_to(project)
        if allowed(relative):files[str(relative)]=resolved
    if not files:
        raise ValueError('No reproducibility files found')
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    manifest={'status':'local_staging_not_published','runtime':runtime_metadata(),
              'files':[{'path':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
                       for name,p in sorted(files.items())],
              'limitations':'Not a completed archival release. Credentials, private keys, model weights and caches excluded; datasets require separate acquisition. Clean-environment reproduction and redistribution/licensing audit remain required.'}
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,p in sorted(files.items()):archive.write(p,name)
        archive.writestr('bundle_manifest.json',json.dumps(manifest,indent=2)+'\n')
    # Verify bytes in the saved archive, not just the source files before writing.
    with zipfile.ZipFile(output) as archive:
        for entry in manifest['files']:
            if hashlib.sha256(archive.read(entry['path'])).hexdigest()!=entry['sha256']:
                raise RuntimeError('Archive verification failed')
    return file_identity(output)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',required=True)
    ap.add_argument('--include-results',nargs='*',default=[])
    args=ap.parse_args()
    print(json.dumps(build(args.output,args.include_results),indent=2))
