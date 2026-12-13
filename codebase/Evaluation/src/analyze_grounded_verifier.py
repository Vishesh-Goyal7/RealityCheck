"""Paired analysis and explicit offline escalation replay for grounded runs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import statistics

from run_grounded_verifier import label_for_metric
from cluster_statistics import compare_predictions
from provenance import file_identity


def project(rows,metric):
    projected=[]
    for r in rows:
        pred={k:label_for_metric(v,metric) for k,v in r['baseline_predictions'].items()}
        pred['grounded_llm']=label_for_metric(r['verdict']['label'],metric)
        pred['escalation_replay']=('supported' if r['baseline_predictions']['nli_gated']=='supported'
                                   else pred['grounded_llm'])
        projected.append({'id':r['id'],'pair_id':r['pair_id'],'gold_label':r['gold_label'],'predictions':pred})
    return projected


def analyze(run_dir):
    run_dir=Path(run_dir)
    manifest=json.loads((run_dir/'manifest.json').read_text())
    if manifest['status']!='complete_development_only':
        raise ValueError('Incomplete runs must not be presented as complete comparisons')
    rows=json.loads((run_dir/'detailed_results.json').read_text())
    methods=[*rows[0]['baseline_predictions'],'grounded_llm','escalation_replay']
    output={'inputs':[file_identity(run_dir/p) for p in ['manifest.json','detailed_results.json']],
            'methods':{},'paired_statistics':{},'scope':'development only; not final test or correction accuracy',
            'actual_grounded_calls':len(rows),
            'escalation_replay_calls_required':sum(r['baseline_predictions']['nli_gated']!='supported' for r in rows),
            'replay_cost_note':'Hypothetical calls required by offline replay, not savings on the calls already made.'}
    for metric in ['selective','binary_faithfulness']:
        projected=project(rows,metric)
        output['methods'][metric]={}
        for method in methods:
            counts=Counter((r['gold_label'],r['predictions'][method]) for r in projected)
            n=len(rows)
            correct=sum(c for (a,b),c in counts.items() if a==b)
            positives=sum(c for (g,p),c in counts.items() if g=='hallucinated')
            negatives=n-positives
            tp=counts[('hallucinated','hallucinated')]
            fp=counts[('supported','hallucinated')]
            output['methods'][metric][method]={'n':n,'correct_count':correct,'accuracy':correct/n,
                'hallucination_recall':tp/positives if positives else None,
                'hallucination_precision':tp/(tp+fp) if tp+fp else None,
                'false_positive_rate':fp/negatives if negatives else None,
                'prediction_counts':dict(Counter(r['predictions'][method] for r in projected))}
        output['paired_statistics'][metric]=[
            compare_predictions(projected,candidate=candidate,baseline=baseline)
            for candidate,baseline in [('grounded_llm','full'),('grounded_llm','nli_only'),
                                       ('grounded_llm','nli_contextual'),('escalation_replay','grounded_llm'),
                                       ('escalation_replay','nli_gated')]]
    output['median_call_latency_seconds']=statistics.median(r['latency_seconds'] for r in rows)
    for field in ['prompt_tokens','completion_tokens','total_tokens']:
        values=[r['raw_api_response'].get('usage',{}).get(field) for r in rows]
        output[field]={'reported_calls':sum(isinstance(v,(int,float)) for v in values),
                       'sum_where_reported':sum(v for v in values if isinstance(v,(int,float)))}
    return output


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--run-dir',required=True)
    ap.add_argument('--output',required=True)
    args=ap.parse_args()
    with Path(args.output).open('x') as f:
        json.dump(analyze(args.run_dir),f,indent=2)
        f.write('\n')
