import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from semantic_scorer import SemanticScorer


class SemanticScorerTests(unittest.TestCase):
    def test_cached_batch_scores_match_pairwise_reference_scores(self):
        class Model:
            def __init__(self): self.calls=0
            def encode(self,texts,**kwargs):
                self.calls+=1
                return np.asarray([[1.,0.] if 'Paris' in t else [0.,1.] for t in texts])
        scorer=SemanticScorer(disable_embeddings=True)
        scorer.model=Model()
        refs=['Paris is in France.','Berlin is in Germany.']
        expected=max([(r,scorer.similarity('Paris', [r])) for r in refs],key=lambda p:p[1])
        actual=scorer.best_reference('Paris',refs)
        self.assertEqual(actual,expected)
        calls=scorer.model.calls
        self.assertEqual(scorer.best_reference('Paris',refs),actual)
        self.assertEqual(scorer.model.calls,calls)
