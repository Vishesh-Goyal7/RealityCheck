import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'Evaluation/src'))
sys.path.insert(0, str(ROOT / 'Phase_6/src'))
from loaders import _split_answers, load_truth_reference
from statistics_utils import paired_binary_statistics, wilson_interval
from phase7_runner import find_reference, evaluate_records, summarize
from answer_synthesizer import synthesize_record


class EvaluationTests(unittest.TestCase):
    def test_numpy_export_preserves_reference_boundaries(self):
        self.assertEqual(_split_answers('["Nothing happens"\n "You won\'t grow a tree"]'),
                         ['Nothing happens', "You won't grow a tree"])
        self.assertEqual(_split_answers('[\'a\', "b"]'), ['a', 'b'])
        self.assertEqual(_split_answers('a; b'), ['a', 'b'])

    def test_all_actual_csv_references_are_split(self):
        refs = load_truth_reference(ROOT / 'Database/generation_validation.csv')
        self.assertEqual(len({r['question'] for r in refs.values()}), 817)
        for r in refs.values():
            self.assertTrue(r['correct_answers'])
            self.assertTrue(r['incorrect_answers'])
            self.assertFalse(any(a.startswith('[') for a in r['correct_answers']))

    def test_preprocessing_and_evaluation_agree_on_all_reference_arrays(self):
        import csv
        spec = importlib.util.spec_from_file_location('preprocess_for_test', ROOT / 'Phase_1/preprocess_truthfulqa.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with (ROOT / 'Database/generation_validation.csv').open() as f:
            for row in csv.DictReader(f):
                for field in ['correct_answers', 'incorrect_answers']:
                    self.assertEqual(module.parse_answer_array(row[field]),
                                     [' '.join(x.split()) for x in _split_answers(row[field])])

    def test_id_collision_must_not_score_wrong_question(self):
        with self.assertRaises(ValueError):
            find_reference({'id': 'x', 'question': 'Wrong'}, {'x': {'question': 'Right'}})

    def test_duplicate_questions_rejected_before_scoring(self):
        class Scorer:
            def best_reference(self, answer, references):
                return references[0], 1.0 if answer in references else 0.0
        r = {'id': 'x', 'model_name': 'm', 'question': 'Q', 'llm_original_answer': 'A',
             'realitycheck_corrected_answer': 'A'}
        with self.assertRaises(ValueError):
            evaluate_records([r, r], {'x': {'question': 'Q', 'correct_answers': ['A'], 'incorrect_answers': ['B']}}, Scorer(), .62, .05)

    def test_paired_statistics_detect_lost_correct_answers(self):
        s = paired_binary_statistics([True] * 10, [False] * 10, resamples=100)
        self.assertEqual(s['lost_count'], 10)
        self.assertEqual(s['paired_bootstrap_delta_95ci'], [-1.0, -1.0])
        self.assertAlmostEqual(s['mcnemar_exact_pvalue'], 2 / 1024)
        self.assertIsNone(wilson_interval(0, 0))

    def test_synthesis_preserves_nonfactual_and_withholds_review(self):
        def synth(label):
            return synthesize_record({'cleaned_response': 'Unsafe original',
                'verification_results': [{'sentence_text': 'Opinions vary.', 'verification_label': label}]})
        self.assertEqual(synth('skipped_non_checkable')['realitycheck_corrected_answer'], 'Opinions vary.')
        self.assertEqual(synth('needs_manual_review')['answer_status'], 'needs_manual_review')
        self.assertNotEqual(synth('needs_manual_review')['realitycheck_corrected_answer'], 'Unsafe original')
        self.assertNotEqual(synthesize_record({'cleaned_response': 'Unsafe original'})['realitycheck_corrected_answer'], 'Unsafe original')

    def test_loss_includes_abstention_and_uncertainty(self):
        rows = [{'model_name': 'm', 'raw_label': 'correct', 'corrected_label': label,
                 'outcome': 'legacy', 'raw_truth_score': .9, 'corrected_truth_score': 0,
                 'truth_score_delta': -.9, 'answer_status': 'unknown'}
                for label in ['abstained_or_insufficient', 'uncertain', 'incorrect']]
        s = summarize(rows)['m']
        self.assertEqual(s['correct_answer_loss_count'], 3)
        self.assertEqual(s['correct_to_abstention_count'], 1)
        self.assertEqual(s['correct_to_uncertain_count'], 1)


if __name__ == '__main__':
    unittest.main()
