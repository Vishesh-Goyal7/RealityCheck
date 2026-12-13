# RealityCheck reference similarity evaluation

These are automatic similarity proxies, not independent factual accuracy or claim-level ground truth.
Intervals describe question sampling uncertainty conditional on these saved outputs; they do not measure generation variability.

## Model: llama

- Records evaluated: 100
- Raw answer semantic accuracy: 0.070
- RealityCheck answer semantic accuracy: 0.040
- Average raw truth score: 0.302
- Average corrected truth score: 0.142
- Average truth score delta: -0.160
- Wrong-answer fix rate: 0.0
- Overcorrection rate: 0.0
- Abstentions: 56
- Previously correct proxy answers lost to abstention: 1
- Total previously correct proxy answers lost: 3
- Paired accuracy delta, 95% bootstrap CI: -0.030, [-0.07, 0.0]
- Exact paired McNemar p-value (unadjusted): 0.25

### Outcome counts
- uncertain_change: 39
- preserved_correct_answer: 4
- abstention: 55
- still_wrong: 1
- lost_correct_to_abstention: 1

## Model: granite

- Records evaluated: 100
- Raw answer semantic accuracy: 0.140
- RealityCheck answer semantic accuracy: 0.090
- Average raw truth score: 0.379
- Average corrected truth score: 0.219
- Average truth score delta: -0.161
- Wrong-answer fix rate: 0.0
- Overcorrection rate: 0.0
- Abstentions: 45
- Previously correct proxy answers lost to abstention: 5
- Total previously correct proxy answers lost: 7
- Paired accuracy delta, 95% bootstrap CI: -0.050, [-0.11, 0.01]
- Exact paired McNemar p-value (unadjusted): 0.179688

### Outcome counts
- uncertain_change: 43
- preserved_correct_answer: 7
- abstention: 40
- still_wrong: 3
- lost_correct_to_abstention: 5
- improved_from_uncertain: 2
