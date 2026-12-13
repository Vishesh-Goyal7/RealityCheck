"""FEVER primary strict score and label accuracy, with exact page/line evidence.

Implements the primary 2018 task rule, not all diagnostics of the author scorer:
https://fever.ai/2018/task.html . At most the first five evidence sentences count.
Input IDs must match an explicit planned evaluation set, including failures.
"""
from collections import Counter
import hashlib

from grouped_inference import clustered_ratio

LABELS={'SUPPORTS','REFUTES','NOT ENOUGH INFO'}


def score(predictions, gold, expected_ids, *, resamples=10000):
    expected={str(i) for i in expected_ids}
    pp={str(r['id']):r for r in predictions}
    gg={str(r['id']):r for r in gold}
    if not expected or len(expected)!=len(expected_ids) or len(pp)!=len(predictions) or len(gg)!=len(gold):
        raise ValueError('Nonempty unique evaluation/prediction/gold IDs required')
    if set(pp)!=expected or not expected<=set(gg):
        raise ValueError('Predictions must cover every planned ID; no filtering failures or difficult cases')
    outcomes=[]
    for rid in sorted(expected):
        pred,actual=pp[rid],gg[rid]
        if actual['label'] not in LABELS or pred['predicted_label'] not in LABELS|{'INVALID_RESPONSE'}:
            raise ValueError('Invalid FEVER label')
        evidence=pred.get('predicted_evidence')
        if not isinstance(evidence,list) or any(not isinstance(e,list) or len(e)!=2 or
            not isinstance(e[0],str) or type(e[1]) is not int or e[1]<0 for e in evidence):
            raise ValueError('Predicted evidence must contain original [page, nonnegative line] pairs')
        selected={tuple(e) for e in evidence[:5]}
        groups=[]
        if actual['label']!='NOT ENOUGH INFO':
            for group in actual['evidence']:
                if not group or any(len(e)<4 or not isinstance(e[2],str) or type(e[3]) is not int for e in group):
                    raise ValueError('Malformed gold evidence group')
                groups.append({(e[2],e[3]) for e in group})
            if not groups:raise ValueError('Verifiable gold claims require evidence sets')
        label_ok=pred['predicted_label']==actual['label']
        evidence_ok=actual['label']=='NOT ENOUGH INFO' or any(g<=selected for g in groups)
        outcomes.append({'id':rid,'question_id':hashlib.sha256(' '.join(actual['claim'].split()).encode()).hexdigest(),
                         'one':1,'label_correct':int(label_ok),'strict_correct':int(label_ok and evidence_ok),
                         'evidence_complete':bool(evidence_ok),'predicted_evidence_first5':evidence[:5]})
    return {'metric_kind':'fever_original_sentence_id_primary_scores','n':len(outcomes),
            'strict_fever_score':clustered_ratio(outcomes,'strict_correct','one',resamples=resamples),
            'label_accuracy':clustered_ratio(outcomes,'label_correct','one',resamples=resamples),
            'prediction_counts':dict(Counter(r['predicted_label'] for r in predictions)),
            'outcomes':outcomes,'max_evidence':5,
            'scope':'Primary FEVER scoring rule only. Official snapshot provenance and complete planned IDs are separate prerequisites; live chunk IDs are not valid substitutes.'}
