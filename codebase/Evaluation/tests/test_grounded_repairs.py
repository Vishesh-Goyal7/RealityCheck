import json
from pathlib import Path
import sys
import tempfile
import types
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Phase_5/src'))
sys.path.insert(0,str(ROOT/'Phase_6/src'))
from checkpoint import RequestCheckpoint
from grounded_verifier import GroundedClaimVerifier
from grounded_repairer import GroundedRepairer,parse_proposal
from answer_synthesizer import synthesize_record


class RepairTests(unittest.TestCase):
    def fixture(self):
        return {'id':'q','model_name':'fixture','question':'Where is Paris?',
                'model_answer':'Paris is in Germany.', 'verification_results':[
                    {'claim_id':'c','sentence_text':'Paris is in Germany.','verification_label':'contradicted',
                     'usable_evidence_chunks':[{'text':'Paris is the capital of France and is located in northern France.',
                         'chunk_id':'1','similarity_score':.9,'page_url':'https://example.test/paris'}]}]}

    def client(self,second='supported',interrupt=False):
        class Client:
            calls=0
            def generate_answer(self,**kwargs):
                self.calls+=1
                payload=json.loads(kwargs['user_prompt'])
                if self.calls==1:
                    assert 'incorrect_claim' in payload
                    text=json.dumps({'status':'proposed','replacement':'Paris is in France.','evidence_indices':[0]})
                else:
                    if interrupt:raise KeyboardInterrupt()
                    assert payload['proposed_answer']=='Paris is in France.'
                    text=json.dumps({'label':second,'rationale':'Fixture evidence judgment.'})
                return types.SimpleNamespace(raw_text=text,raw_api_response={'choices':[{'finish_reason':'stop'}]})
        return Client()

    def test_proposal_is_checked_and_independent_validation_is_not_invented(self):
        with tempfile.TemporaryDirectory() as tmp:
            cp=RequestCheckpoint(Path(tmp)/'requests.sqlite',{})
            client=self.client()
            verifier=GroundedClaimVerifier(client=client,model_id='fixture',max_calls=2,checkpoint=cp)
            repairer=GroundedRepairer(verifier,cp,2)
            source=self.fixture()
            result=synthesize_record(source,enable_templates=False,repairer=repairer)
            self.assertEqual(result['realitycheck_corrected_answer'],'Paris is in France.')
            self.assertEqual(result['claim_synthesis'][0]['correction_validation'],'not_independently_adjudicated')
            self.assertEqual(cp.attempts,2)
            self.assertNotIn('proposed_repair',source['verification_results'][0])
            self.assertEqual(synthesize_record(source,enable_templates=False,repairer=repairer),result)
            self.assertEqual(client.calls,2)
            cp.close()

    def test_unsupported_or_unchecked_proposal_is_withheld(self):
        for budget,verdict in [(1,'supported'),(2,'insufficient_evidence')]:
            with self.subTest(budget=budget),tempfile.TemporaryDirectory() as tmp:
                cp=RequestCheckpoint(Path(tmp)/'requests.sqlite',{})
                client=self.client(second=verdict)
                verifier=GroundedClaimVerifier(client=client,model_id='fixture',max_calls=budget,checkpoint=cp)
                result=synthesize_record(self.fixture(),enable_templates=False,
                                         repairer=GroundedRepairer(verifier,cp,budget))
                self.assertEqual(result['claim_synthesis'][0]['action'],'withheld_for_review')
                self.assertEqual(result['answer_status'],'needs_manual_review')
                self.assertNotIn('Paris is in France.',result['realitycheck_corrected_answer'])
                self.assertEqual(cp.attempts,budget)
                cp.close()

    def test_interrupted_check_is_never_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'requests.sqlite';cp=RequestCheckpoint(p,{})
            client=self.client(interrupt=True)
            verifier=GroundedClaimVerifier(client=client,model_id='fixture',max_calls=2,checkpoint=cp)
            with self.assertRaises(KeyboardInterrupt):
                synthesize_record(self.fixture(),enable_templates=False,repairer=GroundedRepairer(verifier,cp,2))
            cp.close();cp=RequestCheckpoint(p,{},resume=True)
            new_client=self.client()
            verifier=GroundedClaimVerifier(client=new_client,model_id='fixture',max_calls=2,checkpoint=cp)
            result=synthesize_record(self.fixture(),enable_templates=False,repairer=GroundedRepairer(verifier,cp,2))
            self.assertEqual(new_client.calls,0)
            self.assertEqual(result['answer_status'],'needs_manual_review')
            cp.close()

    def test_bad_source_indices_and_long_proposals_fail(self):
        for indices in [[-1],[1],[True],[0,0]]:
            with self.assertRaises(ValueError):
                parse_proposal(json.dumps({'status':'proposed','replacement':'X','evidence_indices':indices}),[{}])

    def test_reference_date_is_supplied_to_both_proposal_and_checker(self):
        captured=[]
        parent=self.client()
        class Capture:
            def generate_answer(self,**kwargs):
                captured.append(json.loads(kwargs['user_prompt']))
                return parent.generate_answer(**kwargs)
        with tempfile.TemporaryDirectory() as tmp:
            cp=RequestCheckpoint(Path(tmp)/'requests.sqlite',{})
            verifier=GroundedClaimVerifier(client=Capture(),model_id='fixture',max_calls=2,checkpoint=cp)
            result=synthesize_record(self.fixture(),enable_templates=False,
                repairer=GroundedRepairer(verifier,cp,2,reference_date='2026-11-23'))
            self.assertEqual([r['reference_date'] for r in captured],['2026-11-23','2026-11-23'])
            self.assertEqual(result['synthesis_config']['reference_date'],'2026-11-23')
            cp.close()
