import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from run_external_benchmark import sample_tasks, nli_only_label


class BenchmarkProtocolTests(unittest.TestCase):
    def test_fever_stratifies_and_does_not_expose_gold_evidence(self):
        rows = [{'id': i, 'label': label, 'claim': f'Claim {i}', 'evidence': 'GOLD_SENTINEL'}
                for i, label in enumerate(['SUPPORTS', 'REFUTES', 'NOT ENOUGH INFO'])]
        tasks = sample_tasks(rows, 'fever', 3, 42)
        self.assertEqual({t['gold'] for t in tasks}, {'supported', 'contradicted', 'insufficient_evidence'})
        self.assertNotIn('GOLD_SENTINEL', str(tasks))
        self.assertEqual(tasks, sample_tasks(rows, 'fever', 3, 42))

    def test_halueval_samples_both_answers_as_one_question_group(self):
        rows = [{'question': 'Q', 'knowledge': 'K', 'right_answer': 'Right', 'hallucinated_answer': 'Wrong'}]
        tasks = sample_tasks(rows, 'halueval', 1, 42)
        self.assertEqual([t['gold'] for t in tasks], ['supported', 'hallucinated'])
        self.assertEqual(tasks[0]['pair_id'], tasks[1]['pair_id'])

    def test_nli_abstains_on_conflicting_or_missing_evidence(self):
        self.assertEqual(nli_only_label({'chunk_verifications': []}), 'insufficient_evidence')
        self.assertEqual(nli_only_label({'chunk_verifications': [
            {'entailment_score': .9, 'contradiction_score': .02},
            {'entailment_score': .02, 'contradiction_score': .9}]}), 'insufficient_evidence')

    def test_group_selection_cannot_cross_the_frozen_split(self):
        rows = [{'question': f'Q{i}', 'knowledge': 'K', 'right_answer': 'Right', 'hallucinated_answer': 'Wrong'} for i in range(3)]
        tasks = sample_tasks(rows, 'halueval', 1, 42, allowed_ids={2})
        self.assertEqual({r['pair_id'] for r in tasks}, {'2'})
