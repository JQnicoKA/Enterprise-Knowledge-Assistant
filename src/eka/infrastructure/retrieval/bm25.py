"""In-memory Okapi BM25 index.

A dependency-free lexical ranking function. Suitable for moderate corpora and
fully offline tests; a production deployment would back the same ``Retriever``
port with a search engine (OpenSearch/Elasticsearch) or Qdrant sparse vectors.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field

from eka.domain.entities import Chunk
from eka.infrastructure.retrieval.tokenization import tokenize


@dataclass(slots=True)
class _Document:
    chunk: Chunk
    length: int
    term_freq: Counter[str] = field(default_factory=Counter)


class BM25Index:
    """Okapi BM25 over an in-memory set of chunks."""

    def __init__(self, *, k1: float = 1.5, b: float = 0.75) -> None:
        self._k1 = k1
        self._b = b
        self._documents: list[_Document] = []
        self._idf: dict[str, float] = {}
        self._avgdl = 0.0

    @property
    def size(self) -> int:
        """Number of indexed documents."""
        return len(self._documents)

    def build(self, chunks: Sequence[Chunk]) -> None:
        """(Re)build the index from the given chunks."""
        self._documents = []
        doc_freq: Counter[str] = Counter()

        for chunk in chunks:
            tokens = tokenize(chunk.content)
            if not tokens:
                continue
            term_freq = Counter(tokens)
            self._documents.append(_Document(chunk=chunk, length=len(tokens), term_freq=term_freq))
            doc_freq.update(term_freq.keys())

        count = len(self._documents)
        self._avgdl = sum(doc.length for doc in self._documents) / count if count else 0.0
        self._idf = {
            term: math.log(1 + (count - freq + 0.5) / (freq + 0.5))
            for term, freq in doc_freq.items()
        }

    def search(self, query: str, top_k: int) -> list[tuple[Chunk, float]]:
        """Return up to ``top_k`` ``(chunk, score)`` pairs ranked by BM25 score."""
        query_terms = tokenize(query)
        if not query_terms or not self._documents:
            return []

        scored: list[tuple[Chunk, float]] = []
        for document in self._documents:
            score = self._score(query_terms, document)
            if score > 0.0:
                scored.append((document.chunk, score))

        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_k]

    def _score(self, query_terms: list[str], document: _Document) -> float:
        score = 0.0
        for term in query_terms:
            frequency = document.term_freq.get(term)
            if not frequency:
                continue
            idf = self._idf.get(term, 0.0)
            denominator = frequency + self._k1 * (
                1 - self._b + self._b * document.length / self._avgdl
            )
            score += idf * (frequency * (self._k1 + 1)) / denominator
        return score


__all__ = ["BM25Index"]
