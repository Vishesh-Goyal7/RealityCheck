import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Phase_5/src'))
from nli_policy import choose_gated_nli


def chunk(support, contradiction, relevance=.8, overlap=.6):
    return {'entailment_score': support, 'contradiction_score': contradiction,
            'phase5_usable_score': relevance, 'core_overlap': overlap}


class NLIPolicyTests(unittest.TestCase):
    def test_relational_contradiction_needs_no_negation_word(self):
        self.assertEqual(choose_gated_nli([chunk(.01,.98)])['label'],'contradicted')

    def test_entity_or_relevance_mismatch_cannot_create_a_verdict(self):
        self.assertEqual(choose_gated_nli([chunk(.99,.001,overlap=0)])['label'],'insufficient_evidence')
        self.assertEqual(choose_gated_nli([chunk(.001,.99,relevance=.2)])['label'],'insufficient_evidence')

    def test_competing_sources_and_neutral_outputs_abstain(self):
        self.assertEqual(choose_gated_nli([chunk(.95,.01),chunk(.01,.96)])['label'],'insufficient_evidence')
        self.assertEqual(choose_gated_nli([chunk(.02,.02)])['label'],'insufficient_evidence')

    def test_confidence_is_the_actual_model_score(self):
        r=choose_gated_nli([chunk(.81,.1)])
        self.assertEqual(r['label'],'supported')
        self.assertEqual(r['support_score'],.81)
