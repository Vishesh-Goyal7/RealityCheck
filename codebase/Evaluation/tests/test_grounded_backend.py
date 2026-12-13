import json
import sys
import types
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Phase_5/src'))
sys.path.insert(0,str(ROOT/'Evaluation/src'))
from grounded_policy import SYSTEM
from grounded_verifier import GroundedClaimVerifier
from run_grounded_verifier import SYSTEM as EXPERIMENT_SYSTEM


class GroundedBackendTests(unittest.TestCase):
    def evidence(self):
        return {'claim_id':'c','sentence_text':'Paris is in France.','evidence_chunks':[
            {'text':'Paris is the capital of France and is located in northern France.',
             'similarity_score':.8,'chunk_id':'e','page_title':'Paris','page_url':'https://example.test/paris'}]}

    def test_backend_uses_frozen_prompt_and_has_no_invented_probability(self):
        self.assertEqual(SYSTEM,EXPERIMENT_SYSTEM)
        class Client:
            def generate_answer(self,**kwargs):
                self.payload=json.loads(kwargs['user_prompt'])
                return types.SimpleNamespace(raw_text='{"label":"supported","rationale":"Evidence states the location."}',
                    raw_api_response={'choices':[{'finish_reason':'stop'}]})
        client=Client()
        v=GroundedClaimVerifier(client=client,model_id='test',max_calls=1)
        r=v.verify_record({'question':'Where is Paris?','evidence_results':[self.evidence()]})
        self.assertEqual(client.payload['question'],'Where is Paris?')
        self.assertEqual(r['verification_results'][0]['verification_label'],'supported')
        self.assertIsNone(r['verification_results'][0]['support_score'])
        self.assertEqual(v.verify_claim(self.evidence())['verification_label'],'needs_manual_review')
        self.assertEqual(v.calls_made,1)

    def test_empty_evidence_does_not_call_model_and_errors_require_review(self):
        class Client:
            def generate_answer(self,**kwargs):raise RuntimeError('failure')
        v=GroundedClaimVerifier(client=Client(),model_id='test')
        self.assertEqual(v.verify_claim({'sentence_text':'A'})['verification_label'],'insufficient_evidence')
        self.assertEqual(v.calls_made,0)
        r=v.verify_claim(self.evidence())
        self.assertEqual(r['verification_label'],'needs_manual_review')
        self.assertTrue(r['needs_manual_review'])
