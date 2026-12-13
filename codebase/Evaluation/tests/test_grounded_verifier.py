import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from run_grounded_verifier import make_payload,parse_verdict,label_for_metric


class GroundedVerifierTests(unittest.TestCase):
    def test_model_payload_excludes_labels_and_condition_identifiers(self):
        p=make_payload({'question':'Q','claim':'A','id':'GOLD_SENTINEL',
                        'gold_label':'GOLD_SENTINEL','predictions':{'full':'GOLD_SENTINEL'},
                        'full':{'chunk_verifications':[{'text':'Evidence'}]}})
        self.assertEqual(set(p),{'question','proposed_answer','evidence'})
        self.assertNotIn('GOLD_SENTINEL',str(p))

    def test_invalid_outputs_are_not_scored_as_supported(self):
        with self.assertRaises(ValueError):parse_verdict('{"label":"yes","rationale":"x"}')
        self.assertEqual(label_for_metric('invalid_response','binary_faithfulness'),'invalid_response')

    def test_selective_and_binary_mapping_are_explicitly_different(self):
        self.assertEqual(label_for_metric('insufficient_evidence','selective'),'abstained')
        self.assertEqual(label_for_metric('insufficient_evidence','binary_faithfulness'),'hallucinated')
