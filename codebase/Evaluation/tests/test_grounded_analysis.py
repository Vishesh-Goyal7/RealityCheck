import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from analyze_grounded_verifier import project


class GroundedAnalysisTests(unittest.TestCase):
    def test_replay_keeps_supported_nli_even_if_grounded_model_disagrees(self):
        rows=[{'id':'1','pair_id':'1','gold_label':'hallucinated',
               'baseline_predictions':{'nli_gated':'supported'},'verdict':{'label':'contradicted'}}]
        p=project(rows,'binary_faithfulness')[0]['predictions']
        self.assertEqual(p['grounded_llm'],'hallucinated')
        self.assertEqual(p['escalation_replay'],'supported')

    def test_parser_failure_stays_a_failure_after_binary_mapping(self):
        rows=[{'id':'1','pair_id':'1','gold_label':'hallucinated',
               'baseline_predictions':{'nli_gated':'abstained'},'verdict':{'label':'invalid_response'}}]
        p=project(rows,'binary_faithfulness')[0]['predictions']
        self.assertEqual(p['grounded_llm'],'invalid_response')
        self.assertEqual(p['escalation_replay'],'invalid_response')
