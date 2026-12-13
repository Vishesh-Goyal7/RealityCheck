"""Paired capacity comparisons only when inputs, evidence and code match."""
import argparse
import json
from pathlib import Path

from cluster_statistics import compare_predictions
from provenance import file_identity


def compare_runs(candidate_dir, baseline_dir, methods):
    candidate_dir, baseline_dir = Path(candidate_dir), Path(baseline_dir)
    manifests = [json.loads((p/'manifest.json').read_text()) for p in [candidate_dir,baseline_dir]]
    for field in ['input','split_manifest']:
        if manifests[0][field]['sha256'] != manifests[1][field]['sha256']:
            raise ValueError(f'Mismatched {field}')
    for field in ['partition','reference_date','candidate']:
        if manifests[0][field] != manifests[1][field]:
            raise ValueError(f'Mismatched {field}')
    for field in ['runtime','embedding']:
        if manifests[0].get(field) != manifests[1].get(field):
            raise ValueError(f'Mismatched {field}')
    if manifests[0]['nli'].get('device') != manifests[1]['nli'].get('device'):
        raise ValueError('Classifier devices differ')
    sources = [{r['path']:r['sha256'] for r in m['implementation']} for m in manifests]
    if sources[0] != sources[1]:
        raise ValueError('Inference implementation differs; this is not an isolated capacity comparison')
    rows = [json.loads((p/'detailed_results.json').read_text()) for p in [candidate_dir,baseline_dir]]
    indices = [{r['id']:r for r in rr} for rr in rows]
    if any(len(i)!=len(r) for i,r in zip(indices,rows)) or set(indices[0]) != set(indices[1]):
        raise ValueError('Duplicate or mismatched task IDs')
    for key,a in indices[0].items():
        b = indices[1][key]
        for field in ['question','claim','gold_label','pair_id','qa_contextualization']:
            if a.get(field) != b.get(field):
                raise ValueError(f'Mismatched example field: {field}')
        ea = [c['text'] for c in a['evidence'].get('evidence_chunks',[])]
        eb = [c['text'] for c in b['evidence'].get('evidence_chunks',[])]
        if ea != eb:
            raise ValueError('Retrieved evidence differs')
        for ca,cb in zip(a['evidence'].get('evidence_chunks',[]),b['evidence'].get('evidence_chunks',[])):
            for field in ['similarity_score','adjusted_similarity_score']:
                if abs(float(ca.get(field,0))-float(cb.get(field,0))) > 1e-5:
                    raise ValueError('Evidence relevance scores differ')
    results = []
    for method in methods:
        paired = [{'id':key,'pair_id':a.get('pair_id'),'gold_label':a['gold_label'],
                   'predictions':{'candidate_model':a['predictions'][method],
                                  'baseline_model':indices[1][key]['predictions'][method]}}
                  for key,a in indices[0].items()]
        results.append(dict(compare_predictions(paired,candidate='candidate_model',baseline='baseline_model'),method=method))
    return {'candidate_model':manifests[0]['nli'],'baseline_model':manifests[1]['nli'],
            'matched_examples_evidence_hypotheses_and_inference_code':True,
            'comparisons':results,'inputs':[file_identity(p/name) for p in [candidate_dir,baseline_dir]
                                           for name in ['manifest.json','detailed_results.json']]}


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--candidate-dir',required=True)
    ap.add_argument('--baseline-dir',required=True)
    ap.add_argument('--methods',nargs='+',default=['full','nli_only','nli_gated','nli_contextual'])
    ap.add_argument('--output',required=True)
    args=ap.parse_args()
    result=compare_runs(args.candidate_dir,args.baseline_dir,args.methods)
    with Path(args.output).open('x') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
