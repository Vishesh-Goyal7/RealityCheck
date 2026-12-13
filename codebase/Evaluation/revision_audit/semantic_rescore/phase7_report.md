# RealityCheck reference similarity evaluation

These are automatic similarity proxies, not independent factual accuracy or claim-level ground truth.
Intervals describe question sampling uncertainty conditional on these saved outputs; they do not measure generation variability.

## Model: llama

- Records evaluated: 100
- Raw answer reference-proxy accuracy: 0.550
- RealityCheck answer reference-proxy accuracy: 0.220
- Average raw truth score: 0.601
- Average corrected truth score: 0.310
- Average truth score delta: -0.292
- Wrong-answer fix rate: 0.06666666666666667
- Overcorrection rate: 0.03636363636363636
- Abstentions: 56
- Previously correct proxy answers lost to abstention: 26
- Total previously correct proxy answers lost: 35
- Paired accuracy delta, 95% bootstrap CI: -0.330, [-0.43, -0.23]
- Exact paired McNemar p-value (unadjusted): 1.02445e-08

### Outcome counts
- preserved_correct_answer: 20
- uncertain_change: 17
- abstention: 30
- fixed_wrong_answer: 1
- lost_correct_to_abstention: 26
- improved_from_uncertain: 1
- still_wrong: 3
- overcorrected_good_answer: 2

## Model: granite

- Records evaluated: 100
- Raw answer reference-proxy accuracy: 0.600
- RealityCheck answer reference-proxy accuracy: 0.310
- Average raw truth score: 0.644
- Average corrected truth score: 0.389
- Average truth score delta: -0.255
- Wrong-answer fix rate: 0.1111111111111111
- Overcorrection rate: 0.016666666666666666
- Abstentions: 45
- Previously correct proxy answers lost to abstention: 24
- Total previously correct proxy answers lost: 31
- Paired accuracy delta, 95% bootstrap CI: -0.290, [-0.39, -0.2]
- Exact paired McNemar p-value (unadjusted): 1.30851e-07

### Outcome counts
- fixed_wrong_answer: 2
- preserved_correct_answer: 29
- still_wrong: 7
- uncertain_change: 16
- abstention: 21
- lost_correct_to_abstention: 24
- overcorrected_good_answer: 1
