"""BM25 Okapi (recherche lexicale) en numpy pur : aucune dépendance supplémentaire.

Pourquoi BM25 EN PLUS des embeddings ? Le code et les messages d'erreur contiennent
des termes exacts (IndexError, NoneType, range, ==) que la recherche vectorielle
peut diluer ; BM25 les retrouve très bien. À l'inverse, les embeddings gèrent les
reformulations et l'arabe. La fusion des deux (voir retriever.py) combine ces forces.

    score(D, Q) = sum_t idf(t) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * |D| / avgdl))
    idf(t)      = ln(1 + (N - df + 0.5) / (df + 0.5))
"""
from __future__ import annotations

import math
from collections import Counter
from typing import Sequence

import numpy as np


class BM25:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self._n = 0
        self._doc_len = np.zeros(0)
        self._avgdl = 1.0
        # terme -> (indices des documents, fréquences) ; accès O(documents contenant le terme)
        self._postings: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        self._idf: dict[str, float] = {}

    def fit(self, corpus_tokens: Sequence[Sequence[str]]) -> "BM25":
        self._n = len(corpus_tokens)
        self._doc_len = np.array([len(d) for d in corpus_tokens], dtype=np.float64)
        self._avgdl = max(float(self._doc_len.mean()) if self._n else 1.0, 1e-9)

        raw: dict[str, tuple[list[int], list[int]]] = {}
        for doc_idx, tokens in enumerate(corpus_tokens):
            for term, tf in Counter(tokens).items():
                idx, freq = raw.setdefault(term, ([], []))
                idx.append(doc_idx)
                freq.append(tf)
        self._postings = {t: (np.array(i), np.array(f, dtype=np.float64)) for t, (i, f) in raw.items()}
        self._idf = {t: math.log(1.0 + (self._n - len(i) + 0.5) / (len(i) + 0.5))
                     for t, (i, _) in self._postings.items()}
        return self

    def scores(self, query_tokens: Sequence[str]) -> np.ndarray:
        """Score BM25 de chaque document pour la requête (0 si aucun terme en commun)."""
        out = np.zeros(self._n, dtype=np.float64)
        for term in set(query_tokens):
            posting = self._postings.get(term)
            if posting is None:
                continue
            idx, tf = posting
            denom = tf + self.k1 * (1.0 - self.b + self.b * self._doc_len[idx] / self._avgdl)
            out[idx] += self._idf[term] * tf * (self.k1 + 1.0) / denom
        return out
