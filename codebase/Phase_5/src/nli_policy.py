"""Generic, inspectable NLI decision policy with relevance gates.

No benchmark entities, cue overrides, or confidence inflation are used.
Conflicting high-confidence evidence leads to abstention.
"""


def choose_gated_nli(chunks, *, support_threshold=.65, contradiction_threshold=.65,
                     margin=.08, min_evidence_score=.52, min_core_overlap=.18):
    eligible = [c for c in chunks if
                float(c.get('phase5_usable_score', 0.0)) >= min_evidence_score and
                float(c.get('core_overlap', 0.0)) >= min_core_overlap]
    result = {'label': 'insufficient_evidence', 'support_score': 0.0,
              'contradiction_score': 0.0, 'best_support': None, 'best_contradiction': None,
              'reason': 'No evidence chunk passed semantic relevance and core-term overlap gates.',
              'eligible_chunk_count': len(eligible)}
    if not eligible:
        return result
    best_support = max(eligible, key=lambda c: c['entailment_score'])
    best_contra = max(eligible, key=lambda c: c['contradiction_score'])
    support = float(best_support['entailment_score'])
    contradiction = float(best_contra['contradiction_score'])
    result.update(support_score=support, contradiction_score=contradiction,
                  best_support=best_support, best_contradiction=best_contra,
                  reason='Relevant evidence does not give a decisive NLI margin; abstaining.')
    if support >= support_threshold and support > contradiction + margin:
        result.update(label='supported', reason='Relevant evidence strongly entails the claim with a decisive NLI margin.')
    elif contradiction >= contradiction_threshold and contradiction > support + margin:
        result.update(label='contradicted', reason='Relevant evidence strongly contradicts the claim with a decisive NLI margin.')
    return result
