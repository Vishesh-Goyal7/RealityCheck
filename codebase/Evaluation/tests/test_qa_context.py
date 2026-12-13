import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Phase_5/src'))
from qa_context import declarative_hypothesis


class QAContextTests(unittest.TestCase):
    def test_fragments_are_given_question_relations(self):
        self.assertEqual(declarative_hypothesis('Who wrote the book?', 'Jane Austen')['text'], 'Jane Austen wrote the book.')
        self.assertEqual(declarative_hypothesis('What is the capital of France?', 'Paris')['text'], 'the capital of France is Paris.')
        self.assertEqual(declarative_hypothesis('Where was Ada born?', 'London')['text'], 'Ada was born in London.')

    def test_wrong_supplied_answer_is_not_replaced_by_known_truth(self):
        self.assertEqual(declarative_hypothesis('What is the capital of France?', 'Tokyo')['text'], 'the capital of France is Tokyo.')

    def test_complete_answers_and_unsupported_questions_do_not_get_corrupted(self):
        self.assertIsNone(declarative_hypothesis('Who promotes the singer?', 'Alex promotes the singer himself.')['text'])
        self.assertIsNone(declarative_hypothesis('How many people attended?', 'Seven')['text'])
        self.assertIsNone(declarative_hypothesis('Is the claim true?', 'No')['text'])
        self.assertIsNone(declarative_hypothesis('Who can these influences be traced back to?', 'Ada')['text'])
