import re
from typing import List, Tuple

_SENTENCE_TRANSFORMERS_AVAILABLE = False
_TFIDF_AVAILABLE = False

try:
    from sentence_transformers import SentenceTransformer
    _SENTENCE_TRANSFORMERS_AVAILABLE = True
except Exception:
    pass

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    _TFIDF_AVAILABLE = True
except Exception:
    pass

class EmbeddingEngine:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.backend = None
        self.model = None
        self.vectorizer = None
        if _SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                self.model = SentenceTransformer(model_name)
                self.backend = "st"
            except Exception:
                self.model = None
        if self.backend is None and _TFIDF_AVAILABLE:
            self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
            self.backend = "tfidf"
        if self.backend is None:
            self.backend = "bow"

    def fit_corpus(self, corpus: List[str]):
        self.corpus = corpus
        if self.backend == "st":
            self._corpus_vecs = self.model.encode(corpus, normalize_embeddings=True, show_progress_bar=False)
        elif self.backend == "tfidf":
            self._corpus_vecs = self.vectorizer.fit_transform(corpus)
        else:
            self._corpus_sets = [set(self._tokenize(text)) for text in corpus]

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"[a-zA-Z0-9]+", text.lower())

    def encode(self, texts: List[str]):
        if self.backend == "st":
            return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        elif self.backend == "tfidf":
            return self.vectorizer.transform(texts)
        else:
            return [set(self._tokenize(t)) for t in texts]

    def top_k(self, queries: List[str], k: int = 3) -> List[List[Tuple[int, float]]]:
        out: List[List[Tuple[int, float]]] = []
        if self.backend in ("st", "tfidf"):
            q_vecs = self.encode(queries)
            sims = (q_vecs @ self._corpus_vecs.T) if self.backend == "st" else cosine_similarity(q_vecs, self._corpus_vecs)
            for row in sims:
                idxs = row.argsort()[::-1][:k]
                out.append([(int(i), float(row[i])) for i in idxs])
            return out
        q_sets = self.encode(queries)
        for qset in q_sets:
            scores = []
            for i, cset in enumerate(self._corpus_sets):
                inter = len(qset & cset)
                union = len(qset | cset) or 1
                scores.append((i, inter / union))
            scores.sort(key=lambda t: t[1], reverse=True)
            out.append(scores[:k])
        return out
