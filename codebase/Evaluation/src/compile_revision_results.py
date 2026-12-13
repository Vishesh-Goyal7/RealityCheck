"""One long-form table for supported saved results, with task identities intact.

Classification development accuracy is never labeled answer-correction accuracy.
Independent correction reports require completed annotations from their scorer.
"""
import argparse
import csv
import json
import math
from pathlib import Path

from provenance import file_identity


def compile_results(paths):
    rows=[]
    for path in paths:
        report=json.loads(Path(path).read_text())
        identity=file_identity(path)
        def add(task,scope,population,method,metric,numerator,denominator,value,ci=None,uncertainty='none'):
            if numerator is not None and denominator is not None:
                if not 0 <= numerator <= denominator or (denominator and abs(numerator/denominator-value)>1e-10):
                    raise ValueError('Result numerator, denominator and rate do not reconcile')
                if not denominator and value is not None:
                    raise ValueError('Undefined denominator must produce null rate')
            if value is not None and (not isinstance(value,(int,float)) or not math.isfinite(value)):
                raise ValueError('Nonfinite result')
            rows.append({'task':task,'scope':scope,'population':population,'method':method,'metric':metric,
                         'numerator':numerator,'denominator':denominator,'value':value,
                         'lower_95ci':ci[0] if ci else None,'upper_95ci':ci[1] if ci else None,
                         'uncertainty':uncertainty,'source_sha256':identity['sha256'],'source':identity['path']})
        if report.get('metric_kind') == 'independently_adjudicated_pipeline_unit_correction':
            conditions={(r['condition'],r['run_id']) for r in report['paired_answer_outcomes']}
            if len(conditions)!=1:
                raise ValueError('Compile one condition/repeat report per input')
            condition,repeat=next(iter(conditions))
            for population,summary in report['summary'].items():
                for name,value in summary['metrics'].items():
                    add('independent_pipeline_unit_correction','independently_adjudicated; protocol scope not inferred',
                        population,f'{condition}/run={repeat}',name,value['numerator'],value['denominator'],
                        value['rate'],value['question_bootstrap_95ci'],'question_cluster_percentile_bootstrap')
                pair=summary['paired_answer_correctness']
                add('independent_answer_correctness','independently_adjudicated; protocol scope not inferred',
                    population,f'{condition}/run={repeat}','paired_accuracy_delta',None,pair['records'],
                    pair['paired_delta'],pair['question_bootstrap_delta_95ci'],'paired_question_cluster_bootstrap')
        elif (report.get('scope') == 'development only; not final test or correction accuracy'
              and set(report.get('methods',{})) == {'selective','binary_faithfulness'}):
            # Stale report protection includes raw prediction recomputation.
            from analyze_grounded_verifier import analyze,project
            from grouped_inference import clustered_accuracy_intervals
            if report != analyze(Path(path).parent):
                raise ValueError('Saved detection analysis differs from raw predictions')
            for metric,methods in report['methods'].items():
                predictions=project(json.loads((Path(path).parent/'detailed_results.json').read_text()),metric)
                intervals=clustered_accuracy_intervals(predictions,list(methods))
                for method,value in methods.items():
                    add('supplied_context_detection','development_only',Path(path).parent.name,
                        method,f'{metric}/label_accuracy',value['correct_count'],value['n'],value['accuracy'],
                        intervals[method],'question_cluster_percentile_bootstrap_numpy42')
                for paired in report['paired_statistics'][metric]:
                    add('supplied_context_detection','development_only',Path(path).parent.name,
                        f'{paired["candidate"]}-vs-{paired["baseline"]}',f'{metric}/paired_accuracy_delta',
                        None,paired['records'],paired['paired_delta'],paired['paired_question_bootstrap_delta_95ci'],
                        'paired_question_cluster_bootstrap_python42')
        else:
            raise ValueError('Unsupported result schema; proxy/smoke outputs cannot silently become final factual accuracy')
    if not rows:
        raise ValueError('No results to compile')
    keys=[tuple(r[k] for k in ['task','scope','population','method','metric']) for r in rows]
    if len(keys)!=len(set(keys)):
        raise ValueError('Duplicate result rows across inputs')
    return rows


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--inputs',nargs='+',required=True)
    ap.add_argument('--output-dir',required=True)
    args=ap.parse_args()
    rows=compile_results(args.inputs)
    out=Path(args.output_dir);out.mkdir(parents=True,exist_ok=False)
    (out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
    with (out/'results.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/'manifest.json').write_text(json.dumps({'inputs':[file_identity(p) for p in args.inputs],
        'source':file_identity(__file__),'rows':len(rows),
        'scope':'Task-specific saved results; not a declaration of final manuscript readiness.'},indent=2)+'\n')
    print('Compiled',len(rows),'task-labelled result rows to',out)
