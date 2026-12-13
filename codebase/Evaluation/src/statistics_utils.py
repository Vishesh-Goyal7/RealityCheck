"""Paired binary outcome statistics; callers must define the scoring rubric.

These intervals quantify variation across questions, not generation-run variance.
"""
from __future__ import annotations

import math
import random


def wilson_interval(successes: int, total: int) -> list[float] | None:
    if not total:
        return None
    z = 1.959963984540054
    p = successes / total
    den = 1 + z * z / total
    center = (p + z * z / (2 * total)) / den
    radius = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / den
    return [max(0.0, center - radius), min(1.0, center + radius)]


def paired_binary_statistics(raw, corrected, *, seed=42, resamples=10000):
    if len(raw) != len(corrected) or not raw:
        raise ValueError('Paired outcomes must have equal nonzero lengths')
    if resamples < 100:
        raise ValueError('Use at least 100 bootstrap resamples')
    n = len(raw)
    gained = sum(not a and b for a, b in zip(raw, corrected))
    lost = sum(a and not b for a, b in zip(raw, corrected))
    discordant = gained + lost
    # Exact two-sided McNemar/binomial test; no asymptotic approximation.
    tail = sum(math.comb(discordant, k) for k in range(min(gained, lost) + 1))
    pvalue = min(1.0, 2 * tail / 2 ** discordant) if discordant else 1.0
    deltas = [int(b) - int(a) for a, b in zip(raw, corrected)]
    rng = random.Random(seed)
    boots = sorted(sum(rng.choices(deltas, k=n)) / n for _ in range(resamples))
    return {
        'n': n, 'raw_success_count': sum(raw), 'corrected_success_count': sum(corrected),
        'raw_rate': sum(raw) / n, 'corrected_rate': sum(corrected) / n,
        'raw_wilson_95ci': wilson_interval(sum(raw), n),
        'corrected_wilson_95ci': wilson_interval(sum(corrected), n),
        'paired_rate_delta': sum(deltas) / n,
        'paired_bootstrap_delta_95ci': [boots[int(.025 * (resamples - 1))], boots[int(.975 * (resamples - 1))]],
        'gained_count': gained, 'lost_count': lost,
        'mcnemar_exact_pvalue': pvalue, 'bootstrap_seed': seed,
        'bootstrap_resamples': resamples,
    }
