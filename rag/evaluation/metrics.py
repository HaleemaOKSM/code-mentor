"""Métriques d'évaluation : fonctions pures, testées dans tests/test_metrics.py.

Convention pour la recherche : la pertinence est évaluée au niveau FICHE (doc_id) et
non chunk. Un chunk de la bonne fiche compte comme un succès ; si plusieurs chunks de
la même fiche sont retournés, seule la première apparition compte (voir `to_doc_ranking`).
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

import numpy as np

from ..text_utils import normalize, tokenize


# ---------------------------------------------------------------------------
# Recherche (retrieval)
# ---------------------------------------------------------------------------
def to_doc_ranking(chunk_ids: Iterable[str]) -> list[str]:
    """['a#0', 'a#3', 'b#1'] -> ['a', 'b'] (ordre conservé, doublons supprimés)."""
    return list(dict.fromkeys(cid.split("#")[0] for cid in chunk_ids))


def first_relevant_rank(ranked: Sequence[str], relevant: set[str], k: int | None = None) -> int | None:
    """Rang (à partir de 1) du premier document pertinent, ou None s'il est absent du top-k."""
    for rank, doc in enumerate(ranked[:k], 1):
        if doc in relevant:
            return rank
    return None


def hit_at_k(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    """1 si au moins un document pertinent figure dans le top-k, sinon 0."""
    return float(first_relevant_rank(ranked, relevant, k) is not None)


def recall_at_k(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    """Part des documents pertinents retrouvés dans le top-k."""
    return len(set(ranked[:k]) & relevant) / len(relevant) if relevant else 0.0


def reciprocal_rank(ranked: Sequence[str], relevant: set[str], k: int | None = None) -> float:
    rank = first_relevant_rank(ranked, relevant, k)
    return 1.0 / rank if rank else 0.0


def ndcg_at_k(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    """nDCG binaire : récompense les bons documents placés tôt dans le classement.

    DCG = sum_i rel_i / log2(i + 1) ; nDCG = DCG / DCG_idéal, donc dans [0, 1].
    """
    dcg = sum(1.0 / math.log2(i + 1) for i, d in enumerate(ranked[:k], 1) if d in relevant)
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(relevant), k) + 1))
    return dcg / ideal if ideal else 0.0


# ---------------------------------------------------------------------------
# Statistiques
# ---------------------------------------------------------------------------
def bootstrap_ci(values: Sequence[float], n_boot: int = 2000, alpha: float = 0.05,
                 seed: int = 0) -> tuple[float, float, float]:
    """Moyenne et intervalle de confiance à (1-alpha) par bootstrap percentile.

    Sur un petit jeu de test (quelques dizaines de questions), un score seul est
    trompeur : l'intervalle montre à quel point il est fiable.
    """
    v = np.asarray(values, dtype=float)
    if len(v) == 0:
        return 0.0, 0.0, 0.0
    rng = np.random.default_rng(seed)
    means = rng.choice(v, size=(n_boot, len(v)), replace=True).mean(axis=1)
    return float(v.mean()), float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))


def percentile(values: Sequence[float], q: float) -> float:
    return float(np.percentile(values, q)) if len(values) else 0.0


def auc_roc(positives: Sequence[float], negatives: Sequence[float]) -> float:
    """Probabilité qu'un score « positif » dépasse un score « négatif » (ex æquo = 0,5).

    Équivaut à l'aire sous la courbe ROC (statistique U de Mann-Whitney).
    """
    if len(positives) == 0 or len(negatives) == 0:
        return float("nan")
    p = np.asarray(positives)[:, None]
    n = np.asarray(negatives)[None, :]
    return float(((p > n).sum() + 0.5 * (p == n).sum()) / (p.size * n.size))


def best_threshold(positives: Sequence[float], negatives: Sequence[float]) -> tuple[float, float]:
    """Seuil maximisant l'indice de Youden J = TPR - FPR ; retourne (seuil, J)."""
    pos, neg = np.asarray(positives), np.asarray(negatives)
    best_t, best_j = 0.0, -1.0
    for t in np.unique(np.concatenate([pos, neg])):
        j = float((pos >= t).mean() - (neg >= t).mean())
        if j > best_j:
            best_t, best_j = float(t), j
    return best_t, best_j


# ---------------------------------------------------------------------------
# Génération (qualité des explications)
# ---------------------------------------------------------------------------
def line_prf(predicted: Iterable[int], gold: Iterable[int]) -> tuple[float, float, float]:
    """Précision, rappel et F1 des lignes désignées par l'avatar.

    Si le code est correct (gold vide) et que l'avatar ne désigne rien, le score est parfait.
    """
    p, g = set(predicted), set(gold)
    if not p and not g:
        return 1.0, 1.0, 1.0
    tp = len(p & g)
    precision = tp / len(p) if p else 0.0
    recall = tp / len(g) if g else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def concept_coverage(text: str, concepts: Sequence[Sequence[str]]) -> float:
    """Part des concepts attendus mentionnés dans la réponse.

    Chaque concept est une liste de variantes acceptées (synonymes, FR/EN) ; il est
    couvert si UNE variante apparaît (comparaison sans accents ni casse).
    """
    if not concepts:
        return 1.0
    norm = normalize(text)
    return sum(any(normalize(v) in norm for v in variants) for variants in concepts) / len(concepts)


def groundedness(answer: str, evidence: str) -> float:
    """Part des mots de l'explication présents dans les sources (code + extraits).

    Mesure lexicale simple de l'ancrage : une réponse qui reste proche des sources a
    un score élevé ; une réponse qui improvise a un score faible. C'est un indicateur,
    pas une preuve sémantique.
    """
    ans, ev = set(tokenize(answer)), set(tokenize(evidence))
    return len(ans & ev) / len(ans) if ans else 0.0
