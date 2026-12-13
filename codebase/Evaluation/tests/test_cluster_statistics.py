import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from cluster_statistics import compare_predictions


class ClusterTests(unittest.TestCase):
    def test_paired_answers_remain_in_question_groups(self):
        rows=[{'id':str(i),'pair_id':str(i//2),'gold_label':'supported',
               'predictions':{'nli_gated':'supported','full':'abstained'}} for i in range(4)]
        r=compare_predictions(rows,resamples=100)
        self.assertEqual(r['question_groups'],2)
        self.assertEqual(r['paired_question_bootstrap_delta_95ci'],[1.,1.])
        with self.assertRaises(ValueError):compare_predictions(rows[:3],resamples=100)
