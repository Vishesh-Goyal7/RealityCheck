import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from run_cove_baseline import factorized_cove


class CoVeTests(unittest.TestCase):
    def test_checks_do_not_see_draft_or_previous_answers(self):
        class Client:
            def __init__(self): self.calls = []
            def generate_answer(self, **kwargs):
                self.calls.append(kwargs)
                responses = ['Where is Paris?\nWhat is the capital of France?', 'Check one', 'Check two', 'Final answer']
                return types.SimpleNamespace(raw_text=responses[len(self.calls)-1])
        c = Client()
        answer, trace = factorized_cove(c, 'model', 'Original query', 'DRAFT_SENTINEL')
        self.assertEqual(answer, 'Final answer')
        self.assertEqual(len(trace), 4)
        for call in c.calls[1:3]:
            self.assertNotIn('DRAFT_SENTINEL', str(call))
            self.assertNotIn('Check one', str(call))
            self.assertNotIn('Original query', str(call))

    def test_malformed_plan_fails_instead_of_using_original(self):
        class Client:
            def generate_answer(self, **kwargs): return types.SimpleNamespace(raw_text='No questions')
        with self.assertRaises(ValueError):
            factorized_cove(Client(), 'model', 'Query', 'Draft')

    def test_reference_date_reaches_all_factorized_calls_without_draft_leak(self):
        class Client:
            def __init__(self):self.calls=[]
            def generate_answer(self,**kwargs):
                self.calls.append(kwargs)
                return types.SimpleNamespace(raw_text=['When was Ada born?\nHow old is Ada?', '1961', '65', 'Final'][len(self.calls)-1])
        c=Client();_,trace=factorized_cove(c,'m','How old is Ada?','DRAFT_SENTINEL',reference_date='2026-11-23')
        self.assertTrue(all('2026-11-23' in r['user_prompt'] for r in c.calls))
        self.assertTrue(all('DRAFT_SENTINEL' not in r['user_prompt'] for r in c.calls[1:3]))
        self.assertEqual([r['user_prompt'] for r in trace],[r['user_prompt'] for r in c.calls])
