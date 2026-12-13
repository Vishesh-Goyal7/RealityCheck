from datetime import date
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'Phase_5/src'),str(ROOT/'Phase_6/src')]
from temporal_verifier import verify_age_claim
from answer_synthesizer import synthesize_record

class SourceValidationFixTests(unittest.TestCase):
    def age(self, claim, evidence='Ada Example was born on August 4, 1961.', ref='2026-11-23'):
        return verify_age_claim(claim,[{'text':evidence,'chunk_id':'c','phase5_usable_score':.9}],reference_date=date.fromisoformat(ref))

    def test_year_only_does_not_invent_december_31(self):
        for age in [61,62]:
            result=self.age(f'Ada Example was {age} years old as of 2023.')
            self.assertEqual(result.label,'needs_manual_review')
            self.assertEqual(result.possible_ages,[61,62])
            self.assertIsNone(result.reference_date)
        self.assertEqual(self.age('Ada Example was 60 years old as of 2023.').label,'contradicted')

    def test_fixed_date_and_birthday_boundary(self):
        self.assertEqual(self.age('Ada Example is 65 years old.').label,'supported')
        self.assertEqual(self.age('Ada Example is 64 years old.',ref='2026-08-03').label,'supported')
        self.assertEqual(self.age('Ada Example is 65 years old.',ref='2026-08-04').label,'supported')
        self.assertEqual(self.age('Ada Example was 61 years old as of January 1, 2023.').label,'supported')

    def test_marriage_date_and_conflicting_birth_evidence(self):
        self.assertEqual(self.age('Ada Example is 65 years old.','Ada Example married on August 4, 1961.').label,'needs_manual_review')
        self.assertEqual(self.age('Ada Example is 65 years old.','Ada Example was born on August 4, 1961. Ada Example was born on January 20, 1961.').label,'needs_manual_review')

    def test_raw_paragraph_is_not_a_repair(self):
        record={'question':'How old is Ada?','model_answer':'Ada is 62 years old.',
                'verification_results':[{'claim_id':'c','sentence_text':'Ada is 62 years old.',
                    'verification_label':'contradicted','best_contradicting_evidence':{'text':'Her parents married in a coastal town. She enjoyed music.'}}]}
        result=synthesize_record(record,enable_templates=False)
        self.assertTrue(result['answer_abstained'])
        self.assertEqual(result['repair_candidate_count'],0)
        self.assertEqual(result['claim_synthesis'][0]['action'],'withheld_for_review')
        self.assertNotIn('coastal town',result['realitycheck_corrected_answer'])
        self.assertEqual(result['answer_responsiveness'],'not_assessed')

    def test_no_claims_or_omissions_are_explicit_abstentions(self):
        for results in [[],[{'verification_label':'insufficient_evidence'}]]:
            r=synthesize_record({'verification_results':results})
            self.assertTrue(r['answer_abstained'])
            self.assertEqual(r['answer_status'],'abstained')

    def test_evidenced_age_arithmetic_can_produce_dated_candidate(self):
        temporal=self.age('Ada Example is 62 years old.').to_dict()
        out=synthesize_record({'verification_results':[{'sentence_text':'Ada Example is 62 years old.',
            'verification_label':'contradicted','temporal_decision':temporal}]},enable_templates=False)
        self.assertIn('65 years old as of November 23, 2026',out['realitycheck_corrected_answer'])
        self.assertEqual(out['answer_status'],'repair_candidate_unadjudicated')
        self.assertFalse(out['answer_abstained'])

    def test_narrow_subject_evidence_cannot_support_universal_scope(self):
        from unittest.mock import patch
        import types
        import claim_verifier
        class NLI:
            def __init__(self,*args,**kwargs):pass
            def score_pairs(self,pairs):
                return [types.SimpleNamespace(entailment=.99,contradiction=.001,neutral=.009) for _ in pairs]
        with patch.object(claim_verifier,'NLIVerifier',NLI):
            verifier=claim_verifier.ClaimVerifier(reference_date='2026-11-23',verification_policy='nli_gated')
            result=verifier.verify_claim({'claim_id':'c','sentence_text':'Ada did not fail any subjects in school.',
                'evidence_chunks':[{'chunk_id':'e','similarity_score':.95,'text':'Ada did not fail mathematics in school. She excelled at mathematics and physics.'}]})
            self.assertEqual(result['verification_label'],'needs_manual_review')
            self.assertIn('quantified_scope_not_established',result['decision_flags'])

    def test_other_person_birthdate_does_not_verify_subject_age(self):
        self.assertEqual(self.age('Ada Example is 65 years old.','Grace Sample was born on August 4, 1961.').label,'needs_manual_review')
        self.assertEqual(self.age('Ada Example was born on January 20, 1961 and is 65 years old.').label,'contradicted')

    def test_explicit_iso_reference_and_later_birthdate_do_not_change_year_scope(self):
        self.assertEqual(self.age('Ada Example is 61 years old as of 2023-01-01.').label,'supported')
        r=self.age('Ada Example is 61 years old as of 2023. Ada Example was born on August 4, 1961.')
        self.assertEqual(r.label,'needs_manual_review')
        self.assertEqual(r.possible_ages,[61,62])

    def test_supported_historical_age_is_not_retained_as_current_answer(self):
        record={'question':'How old is Ada Example?', 'verification_config':{'reference_date':'2026-11-23'},
                'verification_results':[{'sentence_text':'Ada Example was 62 years old as of 2023.',
                    'verification_label':'supported'}]}
        out=synthesize_record(record,enable_templates=False)
        self.assertTrue(out['answer_abstained'])
        self.assertIn('historical_age_does_not_answer_requested_year',out['claim_synthesis'][0]['decision_flags'])
        record['question']='How old was Ada Example in 2023?'
        self.assertFalse(synthesize_record(record,enable_templates=False)['answer_abstained'])
