"""Clustered ratios and paired randomization with explicit sampling units.

Whole questions are resampled/flipped, including every repeat, model and claim
belonging to that question. Undefined bootstrap ratios are reported, not zeroed.
"""
from collections import defaultdict
import math
import random


def clustered_accuracy_intervals(rows, methods, *, cluster='pair_id', seed=42, resamples=10000):
    """Shared table/figure accuracy intervals for complete equal-size groups."""
    import numpy as np
    groups=defaultdict(list)
    for r in rows:
        if not r.get(cluster):raise ValueError('Explicit question cluster required')
        groups[r[cluster]].append(r)
    if not groups or len({len(g) for g in groups.values()}) != 1 or resamples < 100:
        raise ValueError('Nonempty complete equal-size clusters and >=100 resamples required')
    values=np.array([[sum(r['predictions'][m] == r['gold_label'] for r in g)/len(g)
                      for m in methods] for g in groups.values()])
    indices=np.random.default_rng(seed).integers(0,len(values),(resamples,len(values)))
    intervals=np.quantile(values[indices].mean(axis=1),[.025,.975],axis=0,method='lower')
    return {m:intervals[:,i].tolist() if len(groups)>1 else None for i,m in enumerate(methods)}


def clustered_ratio(rows, numerator, denominator, *, cluster='question_id', seed=42, resamples=10000):
    if not rows or resamples < 100:
        raise ValueError('Nonempty data and at least 100 resamples required')
    groups = defaultdict(lambda: [0., 0.])
    for row in rows:
        if row.get(cluster) in (None, ''):
            raise ValueError('Every observation requires a question cluster')
        a, b = row[numerator], row[denominator]
        if not all(isinstance(x, (int,float)) and math.isfinite(x) for x in (a,b)) or not 0 <= a <= b:
            raise ValueError('Ratios require finite 0 <= numerator <= denominator')
        groups[str(row[cluster])][0] += a
        groups[str(row[cluster])][1] += b
    values = [groups[k] for k in sorted(groups)]
    num, den = sum(v[0] for v in values), sum(v[1] for v in values)
    rng = random.Random(seed)
    boots = []
    for _ in range(resamples):
        sampled = rng.choices(values, k=len(values))
        d = sum(v[1] for v in sampled)
        if d:
            boots.append(sum(v[0] for v in sampled) / d)
    boots.sort()
    ci = ([boots[int(.025*(len(boots)-1))], boots[int(.975*(len(boots)-1))]]
          if boots and len(values) > 1 else None)
    return {'numerator': num, 'denominator': den, 'rate': num/den if den else None,
            'question_clusters': len(values), 'question_bootstrap_95ci': ci,
            'bootstrap_resamples': resamples, 'defined_resamples': len(boots),
            'undefined_resamples': resamples-len(boots), 'seed': seed,
            'interval_note': 'Percentile question-cluster bootstrap; resamples with zero denominator excluded and counted. No interval with one cluster.'}


def paired_cluster_test(rows, candidate, baseline, *, cluster='question_id', seed=42,
                        permutations=10000, resamples=10000):
    """Binary outcome mean difference; equal weighting per observed outcome.

    Sign flips use the sharp within-question method-exchangeability null. This
    assumption must suit the final design; it is not guaranteed by pairing alone.
    """
    if not rows or min(permutations,resamples) < 100:
        raise ValueError('Nonempty pairs and at least 100 randomizations/resamples required')
    groups = defaultdict(list)
    for r in rows:
        if r.get(cluster) in (None, '') or r[candidate] not in (0,1) or r[baseline] not in (0,1):
            raise ValueError('Binary complete pairs with explicit question clusters required')
        groups[str(r[cluster])].append(int(r[candidate])-int(r[baseline]))
    values = [(sum(groups[k]),len(groups[k])) for k in sorted(groups)]
    total, n = sum(v[0] for v in values), len(rows)
    observed = total/n
    rng = random.Random(seed)
    boots = []
    for _ in range(resamples):
        sample = rng.choices(values, k=len(values))
        boots.append(sum(v[0] for v in sample)/sum(v[1] for v in sample))
    boots.sort()
    # Zero-difference clusters cannot affect the permutation distribution.
    differences = [v[0] for v in values if v[0]]
    threshold = abs(total)
    if len(differences) <= 16:
        extreme = 0
        draws = 2**len(differences)
        for bits in range(draws):
            statistic = sum(d if bits & (1 << i) else -d for i,d in enumerate(differences))
            extreme += abs(statistic) >= threshold
        p = extreme/draws
        method = 'exact_question_cluster_sign_flip'
    else:
        extreme = sum(abs(sum(d if rng.getrandbits(1) else -d for d in differences)) >= threshold
                      for _ in range(permutations))
        draws = permutations
        p = (extreme+1)/(draws+1)
        method = 'monte_carlo_question_cluster_sign_flip_plus_one'
    return {'records': n, 'question_clusters': len(values),
            'candidate_rate': sum(r[candidate] for r in rows)/n,
            'baseline_rate': sum(r[baseline] for r in rows)/n,
            'paired_delta': observed,
            'question_bootstrap_delta_95ci': [boots[int(.025*(resamples-1))],boots[int(.975*(resamples-1))]] if len(values)>1 else None,
            'pvalue': p, 'test': method, 'randomization_draws': draws,
            'seed': seed, 'bootstrap_resamples': resamples,
            'null_assumption': 'Candidate/baseline exchangeability under a whole-question sign flip; all correlated outcomes in a question flip together.',
            'scope': 'Sampling uncertainty; generation-run variance requires actual repeated runs.'}


def holm_adjust(pvalues):
    if not pvalues or any(not isinstance(p,(int,float)) or not math.isfinite(p) or not 0 <= p <= 1 for p in pvalues):
        raise ValueError('Nonempty finite p-values in [0,1] required')
    order = sorted(range(len(pvalues)), key=lambda i:pvalues[i])
    adjusted, previous = [0.] * len(order), 0.
    for rank,i in enumerate(order):
        previous = min(1., max(previous, (len(order)-rank)*pvalues[i]))
        adjusted[i] = previous
    return adjusted
