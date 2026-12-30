import math
import os
import re
from collections import Counter
from pathlib import Path

import numpy as np

from ai_engineering.llm import embed
from data_engineering.ingest import POLICY_DIR, load_chunks

# "keyword" (BM25, no embedding model needed) or "embedding" (needs EMBED_MODEL in Ollama)
RETRIEVER = os.getenv("RETRIEVER", "keyword")
DEFAULT_MIN_SCORE = 4.5 if RETRIEVER == "keyword" else 0.55

STOPWORDS = set("""a an and any are as at be by can do does for from have how if in is it of often on or our so
soon that the there this to we what when where which who will with you your long""".split())


def tokens(text: str) -> list[str]:
    # Cutting words to 6 letters is a crude stemmer: encrypted / encryption -> "encryp"
    return [w[:6] for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS and len(w) > 1]


class PolicyIndex:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        docs = [f"{c['source']}\n{c['text']}" for c in chunks]
        if RETRIEVER == "keyword":
            self.docs = [Counter(tokens(d)) for d in docs]
            self.avg_len = sum(sum(d.values()) for d in self.docs) / len(self.docs)
            self.df = Counter(w for d in self.docs for w in d)
        else:
            self.vectors = _normalize(embed([f"search_document: {d}" for d in docs]))

    @classmethod
    def build(cls, policy_dir: Path = POLICY_DIR) -> "PolicyIndex":
        chunks = load_chunks(policy_dir)
        if not chunks:
            raise ValueError(f"No policy sections found in {policy_dir}")
        return cls(chunks)

    def search(self, question: str, k: int = 3) -> list[tuple[float, dict]]:
        if RETRIEVER == "keyword":
            scores = np.array([self._bm25(question, d) for d in self.docs])
        else:
            scores = self.vectors @ _normalize(embed([f"search_query: {question}"]))[0]
        top = np.argsort(scores)[::-1][:k]
        return [(float(scores[i]), self.chunks[i]) for i in top]

    def _bm25(self, question: str, doc: Counter, k1: float = 1.2, b: float = 0.75) -> float:
        n, length, score = len(self.docs), sum(doc.values()), 0.0
        for w in set(tokens(question)) & doc.keys():
            idf = math.log(1 + (n - self.df[w] + 0.5) / (self.df[w] + 0.5))
            score += idf * doc[w] * (k1 + 1) / (doc[w] + k1 * (1 - b + b * length / self.avg_len))
        return score


_index: PolicyIndex | None = None


def get_index() -> PolicyIndex:
    """The shared policy index, built once (POLICY_DIR env var overrides the folder)."""
    global _index
    if _index is None:
        _index = PolicyIndex.build(Path(os.getenv("POLICY_DIR") or POLICY_DIR))
    return _index


def _normalize(vectors) -> np.ndarray:
    v = np.array(vectors, dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)
