import sys
import types
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from run_rag_baseline import grounded_answer


class RAGTests(unittest.TestCase):
    def test_retrieval_only_sees_question_and_abstains_without_context(self):
        class Retriever:
            def retrieve_for_claim(self, record, claim):
                assert record == {'question':'Q'}
                assert claim['sentence_text']=='Q'
                return {'evidence_chunks':[]}
        class Client:
            def generate_answer(self, **kwargs): raise AssertionError('No context must not trigger generation')
        answer,trace=grounded_answer(Client(),Retriever(),'m','Q')
        self.assertTrue(answer.startswith('The retrieved evidence is insufficient'))
        self.assertIsNone(trace['model_call'])

    def test_generation_prompt_contains_retrieved_context(self):
        class Retriever:
            def retrieve_for_claim(self,*args):return {'evidence_chunks':[{'text':'EVIDENCE_SENTINEL'}]}
        class Client:
            def generate_answer(self,**kwargs):
                assert 'EVIDENCE_SENTINEL' in kwargs['user_prompt']
                return types.SimpleNamespace(raw_text='Answer')
        answer,_=grounded_answer(Client(),Retriever(),'m','Q')
        self.assertEqual(answer,'Answer')

    def test_reference_date_is_provided_alongside_evidence(self):
        class Retriever:
            def retrieve_for_claim(self,*args):return {'evidence_chunks':[{'text':'Ada was born in 1961.'}]}
        class Client:
            def generate_answer(self,**kwargs):
                assert 'Reference date: 2026-11-23' in kwargs['user_prompt']
                assert 'Ada was born in 1961.' in kwargs['user_prompt']
                return types.SimpleNamespace(raw_text='Candidate answer')
        grounded_answer(Client(),Retriever(),'m','How old is Ada?',reference_date='2026-11-23')
