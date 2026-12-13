from __future__ import annotations
from typing import Iterable
import numpy as np

from text_utils import best_lexical_similarity

class SemanticScorer:
    def __init__(self, model_name: str = 'sentence-transformers/all-MiniLM-L6-v2', disable_embeddings: bool = False,
                 allow_lexical_fallback: bool = False, model_revision: str | None = None):
        self.model_name = model_name
        self.model_revision = model_revision or ('1110a243fdf4706b3f48f1d95db1a4f5529b4d41' if model_name == 'sentence-transformers/all-MiniLM-L6-v2' else None)
        self.model = None
        self.disable_embeddings = disable_embeddings
        self.backend = 'lexical'
        self.load_error = None
        self._embedding_cache = {}
        if not disable_embeddings:
            try:
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer(model_name, revision=self.model_revision)
                self.backend = 'semantic_lexical_blend'
            except Exception as e:
                self.load_error = type(e).__name__
                if not allow_lexical_fallback:
                    raise RuntimeError('Embedding model unavailable. Use --disable-embeddings for an explicitly lexical run, or --allow-lexical-fallback.') from e
                print(f'[WARN] Could not load sentence-transformer {model_name}: {e}')
                print('[WARN] Falling back to lexical similarity only. Install sentence-transformers for semantic evaluation.')
                self.model = None

    def metadata(self):
        return {'backend': self.backend, 'requested_model': self.model_name,
                'model_revision': self.model_revision,
                'load_error': self.load_error, 'semantic_weight': 0.75 if self.model else 0.0,
                'lexical_weight': 0.25 if self.model else 1.0,
                'interpretation': 'reference-similarity proxy, not independent factual ground truth'}

    def similarity(self, answer: str, references: list[str]) -> float:
        if not references:
            return 0.0
        if not answer:
            return 0.0
        lexical = best_lexical_similarity(answer, references)
        if self.model is None:
            return lexical
        texts = [answer] + references
        emb = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        a = emb[0]
        refs = emb[1:]
        sims = np.dot(refs, a)
        semantic = float(np.max(sims)) if len(sims) else 0.0
        # Blend keeps exact/keyword-sensitive behavior while rewarding paraphrases.
        return float(0.75 * semantic + 0.25 * lexical)

    def best_reference(self, answer: str, references: list[str]) -> tuple[str | None, float]:
        if not references:
            return None, 0.0
        if self.model is None or not answer:
            scores = [(r, self.similarity(answer, [r])) for r in references]
            return max(scores, key=lambda x: x[1])
        missing = list(dict.fromkeys(t for t in [answer, *references] if t not in self._embedding_cache))
        if missing:
            vectors = self.model.encode(missing, normalize_embeddings=True, show_progress_bar=False)
            self._embedding_cache.update(zip(missing, vectors))
        a = self._embedding_cache[answer]
        scores = [(r, float(0.75 * np.dot(self._embedding_cache[r], a) +
                           0.25 * best_lexical_similarity(answer, [r]))) for r in references]
        return max(scores, key=lambda x: x[1])
