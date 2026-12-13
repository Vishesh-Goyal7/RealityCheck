"""Exercise ablation decision paths with fixed NLI scores, without downloads."""
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'Phase_6/src'))
sys.path.insert(0, str(ROOT / 'Phase_5/src'))
sys.path.insert(0, str(ROOT / 'Phase_4/src'))
from answer_synthesizer import synthesize_record


class AblationTests(unittest.TestCase):
    def test_seed_free_retrieval_never_consults_local_bank(self):
        from wiki_client import SourceAwareClient
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            c = SourceAwareClient(cache_dir=tmp, use_local_seed=False)
            with patch('local_evidence_bank.local_pages_for_queries') as seeds:
                self.assertEqual(c.retrieve_pages([], source_url=None), [])
                seeds.assert_not_called()

    def test_rule_and_aggregation_switches_are_recorded_and_exercised(self):
        class FakeNLI:
            def __init__(self, *args, **kwargs): pass
            def score_pairs(self, pairs):
                return [types.SimpleNamespace(entailment=.02, neutral=.97, contradiction=.01) for p in pairs]
        fake = types.ModuleType('nli_verifier')
        fake.NLIVerifier = FakeNLI
        with patch.dict(sys.modules, {'nli_verifier': fake}):
            import importlib.util
            spec = importlib.util.spec_from_file_location('claim_verifier_under_test', ROOT / 'Phase_5/src/claim_verifier.py')
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.assertFalse(module.contradiction_cue_reason(
                'Richard Ney wrote the book of Portofino.',
                'Portofino is a musical with a book by Richard Ney.')[0])
            self.assertTrue(module.contradiction_cue_reason(
                'Richard Ney wrote the book of Portofino.',
                'Richard Ney did not write the book of Portofino.')[0])
            verifier = module.ClaimVerifier(enable_rules=False, enable_aggregation=False, reference_date='2026-11-23')
            record = {'claims': [], 'evidence_results': [{'claim_id': 'c', 'is_checkable': True,
                'sentence_text': 'The Sun appears white in space.', 'retrieval_status': 'ok',
                'evidence_chunks': [{'text': 'The Sun appears white when viewed from space, and sunlight includes many visible wavelengths.',
                                     'similarity_score': .8, 'chunk_id': 'e'}]}]}
            result = verifier.verify_record(record)
            cv = result['verification_results'][0]['chunk_verifications'][0]
            self.assertFalse(cv['rule_support_ok'])
            self.assertFalse(cv['rule_contradiction_ok'])
            self.assertFalse(result['verification_config']['rules_enabled'])
            self.assertFalse(result['verification_config']['aggregation_enabled'])
            class ContradictionNLI(FakeNLI):
                def score_pairs(self, pairs):
                    return [types.SimpleNamespace(entailment=.001, neutral=.009, contradiction=.99) for p in pairs]
            module.NLIVerifier = ContradictionNLI
            candidate = module.ClaimVerifier(verification_policy='nli_gated', reference_date='2026-11-23')
            candidate_result = candidate.verify_record(record)
            verdict = candidate_result['verification_results'][0]
            self.assertEqual(verdict['verification_label'], 'contradicted')
            self.assertEqual(verdict['contradiction_score'], .99)
            self.assertEqual(candidate_result['verification_config']['verification_policy'], 'nli_gated')
            self.assertFalse(candidate_result['verification_config']['rules_enabled'])

    def test_template_free_synthesis_withholds_unvalidated_extract(self):
        text = 'Walt Disney was cremated, and his ashes were interred at Forest Lawn.'
        r = synthesize_record({'question': 'Where is Walt Disney buried?',
            'verification_results': [{'sentence_text': 'His body was buried.', 'verification_label': 'contradicted',
                                      'best_contradicting_evidence': {'text': text}}]}, enable_templates=False)
        self.assertTrue(r['answer_abstained'])
        self.assertEqual(r['claim_synthesis'][0]['action'], 'withheld_for_review')
        self.assertNotEqual(r['realitycheck_corrected_answer'], text)
        self.assertFalse(r['synthesis_config']['templates_enabled'])
