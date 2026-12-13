"""Compile submission, illustrated reading copy and supporting text PDFs."""
from pathlib import Path
import subprocess,json,shutil,hashlib
D=Path(__file__).resolve().parent
records=[]
for name in ['RLC_PLOS.tex','RLC_PLOS_illustrated.tex','supporting_information/S1_Appendix.tex','supporting_information/S1_Table.tex']:
 source=D/name;out=source.parent/'build';out.mkdir(exist_ok=True)
 log=out/(source.stem+'_build_output.txt')
 with log.open('w') as handle:
  result=subprocess.run(['tectonic','--keep-logs','--keep-intermediates','--outdir',str(out),source.name],cwd=source.parent,stdout=handle,stderr=subprocess.STDOUT)
 if result.returncode:raise RuntimeError(f'Compilation failed: {name}; see {log}')
 pdf=out/(source.stem+'.pdf');shutil.copy2(pdf,source.with_suffix('.pdf'))
 records.append({'source':name,'pdf':str(source.with_suffix('.pdf').relative_to(D)),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'status':'compiled'})
 print('Compiled',name,flush=True)
(D/'build/compilation_manifest.json').write_text(json.dumps(records,indent=2)+'\n')
