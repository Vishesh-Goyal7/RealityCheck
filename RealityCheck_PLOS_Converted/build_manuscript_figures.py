from pathlib import Path
import json,os,shutil
os.environ['MPLCONFIGDIR']='/private/tmp/rc-manuscript-mpl'
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
R=Path(__file__).resolve().parents[1];D=R/'RealityCheck_PLOS_Converted';F=D/'figures';S=D/'supporting_information';p=json.loads((R/'Docs/revision_results_20261213_completed_only/plot_data.json').read_text())
plt.rcParams.update({'font.family':'Arial','font.size':9,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none'})
def save(fig,name):
 for ext in ['pdf','eps','png','svg','tiff']:
  kw={'dpi':300,'facecolor':'white'}
  if ext=='tiff':kw['pil_kwargs']={'compression':'tiff_lzw'}
  fig.savefig(F/(name+'.'+ext),**kw)
  if ext=='tiff':
   from PIL import Image
   Image.open(F/(name+'.tiff')).convert('RGB').save(F/(name+'.tif'),compression='tiff_lzw',dpi=(300,300))
 plt.close(fig)
fig,ax=plt.subplots(figsize=(6.8,6.7));ax.set(xlim=(0,10),ylim=(0,12));ax.axis('off')
labels=[('1  Preprocessing','Normalize records; preserve question IDs'),('2  Response generation','Hosted model or local Qwen'),('3  Sentence-level extraction','Checkability; context-enriched queries'),('4  Evidence retrieval','Wikipedia search, ranking and filtering'),('5  Verification','Selected NLI policy or hosted grounded checker'),('6  Conservative synthesis','Retain, omit, repair candidate or withhold')]
for i,(a,b) in enumerate(labels):
 y=10.8-i*1.65
 ax.add_patch(FancyBboxPatch((.5,y-.48),6.4,1.05,boxstyle='round,pad=.12',facecolor='#edf3f7',edgecolor='#34566f',linewidth=1))
 ax.text(3.7,y+.18,a,ha='center',va='center',weight='bold',fontsize=10);ax.text(3.7,y-.18,b,ha='center',va='center',fontsize=8.4)
 if i<5:ax.annotate('',xy=(3.7,y-1.08),xytext=(3.7,y-.61),arrowprops={'arrowstyle':'->','color':'#34566f'})
ax.text(7.3,4.6,'HaluEval supplied\nknowledge enters\nat verification',ha='left',va='center',fontsize=8.5)
ax.annotate('',xy=(7.0,4.2),xytext=(9.3,4.2),arrowprops={'arrowstyle':'->'})
ax.text(.5,.45,'Outputs retain evidence, actions, dates and run identity.\nA verdict is not a validated correction.',fontsize=9,color='#34566f')
fig.tight_layout();save(fig,'Fig1')
methods=[('full','Legacy'),('no_rules','Rules disabled'),('nli_only','NLI only'),('nli_gated','Gated NLI'),('nli_contextual','Contextual NLI'),('grounded_llm','Grounded Llama')]
fig,axes=plt.subplots(1,2,figsize=(6.8,4.3),sharey=True)
for ax,sample in zip(axes,['Screen','Validation']):
 for i,(key,label) in enumerate(methods):
  d=p['samples'][sample]['metrics']['binary_faithfulness'][key];v=d['accuracy']*100;lo,hi=np.array(d['question_bootstrap_accuracy_95ci'])*100
  ax.barh(i,v,color='#16836c' if key=='grounded_llm' else '#6485a0',height=.62)
  ax.errorbar(v,i,xerr=[[v-lo],[hi-v]],fmt='none',ecolor='#223746',capsize=2,lw=1)
  ax.text(2,i,f'{v:g}%',va='center',color='white',fontsize=8)
 ax.set(xlim=(0,100),xticks=[0,25,50,75,100],title='Development '+('screen' if sample=='Screen' else 'validation'),xlabel='Binary label agreement (%)')
 ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
axes[0].set(yticks=range(6),yticklabels=[x[1] for x in methods]);axes[0].invert_yaxis();fig.tight_layout();save(fig,'Fig2')
fig,axes=plt.subplots(1,3,figsize=(6.8,3.0))
for ax,key,title in zip(axes,['full','nli_only','grounded_llm'],['Legacy','NLI only','Grounded Llama']):
 # Counts from the frozen validation confusion matrices, recomputed from predictions.
 rows=json.loads((R/'codebase/Evaluation/experiments/halueval_grounded_llama_development_validation_v1/detailed_results.json').read_text())
 mat=np.zeros((2,2),dtype=int)
 for r in rows:
  raw=r['verdict']['label'] if key=='grounded_llm' else r['baseline_predictions'][key]
  pred=0 if raw=='supported' else 1;gold=0 if r['gold_label']=='supported' else 1;mat[gold,pred]+=1
 ax.imshow(mat,cmap='Blues',vmin=0,vmax=40)
 for (i,j),v in np.ndenumerate(mat):ax.text(j,i,f'{v}/40',ha='center',va='center',color='white' if v>=24 else '#172435',fontsize=9)
 ax.set(title=title,xticks=[0,1],xticklabels=['Support','Halluc.'],yticks=[0,1],yticklabels=['Support','Halluc.'],xlabel='Prediction')
axes[0].set_ylabel('Published label');fig.tight_layout();save(fig,'Fig3')
for source,target in [('05_nli_capacity_control','S1_Fig'),('06_local_rerun_coverage','S2_Fig'),('04_detection_and_call_tradeoffs','S3_Fig')]:
 for ext in ['pdf','png','svg']:shutil.copy2(R/'Docs/revision_results_20261213_completed_only'/(source+'.'+ext),S/(target+'.'+ext))
print('Created three manuscript figures and three supporting figures.')
