"""Recherche d'extraits : lexicale (BM25), vectorielle (dense) ou hybride (RRF).

Recherche hybride = Reciprocal Rank Fusion (Cormack et al., 2009) :

    score_RRF(d) = sum_{listes L} 1 / (rrf_k + rang_L(d))

Avantage : elle ne compare que des RANGS, pas des scores. Les scores BM25 (non
bornés) et les cosinus (dans [-1, 1]) n'ont pas la même échelle ; les fusionner
directement obligerait à les calibrer. Aucun hyper-paramètre de pondération à régler.

Une étape de DIVERSITÉ limite le nombre de chunks par fiche (`max_per_doc`) pour
que les k emplacements ne soient pas tous consommés par une seule fiche.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal, Sequence

import numpy as np

from .bm25 import BM25
from .config import settings
from .embeddings import Embedder, get_embedder
from .index import Index, load_index
from .schemas import RetrievedDoc
from .text_utils import tokenize

Mode = Literal["bm25", "dense", "hybrid"]
MODES: tuple[str, ...] = ("bm25", "dense", "hybrid")


def _top_indices(scores: np.ndarray, n: int, *, positive_only: bool = False) -> np.ndarray:
    """Indices des n meilleurs scores, triés par ordre décroissant.

    argpartition évite un tri complet (O(N) au lieu de O(N log N)) ; le tri final
    ne porte que sur n éléments. L'ordre des ex æquo suit l'indice (déterministe).
    """
    n = min(n, len(scores))
    if n <= 0:
        return np.empty(0, dtype=int)
    part = np.argpartition(-scores, n - 1)[:n]
    order = part[np.lexsort((part, -scores[part]))]
    return order[scores[order] > 0] if positive_only else order


class Retriever:
    def __init__(self, index: Index, embedder: Embedder, *, rrf_k: int = 60,
                 candidates: int = 20, max_per_doc: int = 2):
        self.index = index
        self.embedder = embedder
        self.rrf_k = rrf_k
        self.candidates = candidates
        self.max_per_doc = max_per_doc
        self._bm25 = BM25().fit([tokenize(c.index_text) for c in index.chunks])

    # ---- Scores bruts ----------------------------------------------------
    def dense_scores(self, query: str) -> np.ndarray:
        """Cosinus entre la requête et chaque chunk (vecteurs déjà normalisés)."""
        q = self.embedder.encode_queries([query])[0]
        return self.index.vectors @ q

    def bm25_scores(self, query: str) -> np.ndarray:
        return self._bm25.scores(tokenize(query))

    def top_dense_score(self, query: str) -> float:
        """Meilleur cosinus : sert à détecter les questions hors sujet (voir l'évaluation)."""
        s = self.dense_scores(query)
        return float(s.max()) if len(s) else 0.0

    # ---- Recherche -------------------------------------------------------
    def _rank(self, query: str, mode: str) -> list[tuple[int, float]]:
        """Liste ordonnée (indice de chunk, score) avant filtre de diversité."""
        if mode == "dense":
            s = self.dense_scores(query)
            return [(int(i), float(s[i])) for i in _top_indices(s, self.candidates)]
        if mode == "bm25":
            s = self.bm25_scores(query)
            return [(int(i), float(s[i])) for i in _top_indices(s, self.candidates, positive_only=True)]
        if mode == "hybrid":
            fused: dict[int, float] = {}
            for scores, positive in ((self.dense_scores(query), False), (self.bm25_scores(query), True)):
                for rank, i in enumerate(_top_indices(scores, self.candidates, positive_only=positive), 1):
                    fused[int(i)] = fused.get(int(i), 0.0) + 1.0 / (self.rrf_k + rank)
            best_possible = 2.0 / (self.rrf_k + 1)  # un chunk 1er dans les deux listes
            ranked = sorted(fused.items(), key=lambda kv: (-kv[1], kv[0]))
            return [(i, s / best_possible) for i, s in ranked]
        raise ValueError(f"Mode inconnu : {mode!r} (attendu : {', '.join(MODES)})")

    def search(self, query: str, k: int = 4, mode: str = "hybrid",
               max_per_doc: int | None = None) -> list[RetrievedDoc]:
        if not query.strip():
            return []
        cap = self.max_per_doc if max_per_doc is None else max_per_doc
        per_doc: dict[str, int] = {}
        results: list[RetrievedDoc] = []
        for i, score in self._rank(query, mode):
            c = self.index.chunks[i]
            if per_doc.get(c.doc_id, 0) >= cap:
                continue
            per_doc[c.doc_id] = per_doc.get(c.doc_id, 0) + 1
            results.append({"id": c.id, "doc_id": c.doc_id, "title": c.title, "source": c.source,
                            "url": c.url, "text": c.text, "score": round(score, 4)})
            if len(results) == k:
                break
        return results


# --------------------------------------------------------------------------
# API publique du contrat : retrieve(query, k) -> list[RetrievedDoc]
# --------------------------------------------------------------------------
@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    """Charge l'index sauvegardé UNE seule fois (le modèle d'embedding est lourd)."""
    index = load_index(settings.index_dir)
    embedder = get_embedder(index.meta["embedder"])
    return Retriever(index, embedder, rrf_k=settings.rrf_k,
                     candidates=settings.candidates, max_per_doc=settings.max_per_doc)


def retrieve(query: str, k: int | None = None, mode: str | None = None) -> list[RetrievedDoc]:
    """Point d'entrée utilisé par l'agent de Siham."""
    return get_retriever().search(query, k or settings.top_k, mode or settings.search_mode)


def build_retriever(chunks_index: Index, embedder: Embedder, **kwargs) -> Retriever:
    """Raccourci explicite pour les évaluations et les tests (pas de cache global)."""
    return Retriever(chunks_index, embedder, **kwargs)
