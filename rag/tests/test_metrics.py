import math

import numpy as np
import pytest

from rag.evaluation.metrics import (auc_roc, best_threshold, bootstrap_ci, concept_coverage,
                                    first_relevant_rank, groundedness, hit_at_k, line_prf,
                                    ndcg_at_k, recall_at_k, reciprocal_rank, to_doc_ranking)


def test_to_doc_ranking_dedups_in_order():
    assert to_doc_ranking(["a#0", "a#3", "b#1", "a#9", "c#0"]) == ["a", "b", "c"]


def test_ranking_metrics_hand_computed():
    ranked, rel = ["x", "b", "a"], {"a", "b"}
    assert first_relevant_rank(ranked, rel) == 2
    assert hit_at_k(ranked, rel, 1) == 0 and hit_at_k(ranked, rel, 2) == 1
    assert recall_at_k(ranked, rel, 2) == 0.5 and recall_at_k(ranked, rel, 3) == 1.0
    assert reciprocal_rank(ranked, rel) == 0.5
    assert reciprocal_rank(["x"], rel) == 0.0
    # nDCG : DCG = 1/log2(3) + 1/log2(4) ; idéal = 1/log2(2) + 1/log2(3)
    expected = (1 / math.log2(3) + 1 / math.log2(4)) / (1 / math.log2(2) + 1 / math.log2(3))
    assert ndcg_at_k(ranked, rel, 3) == pytest.approx(expected)


def test_ndcg_is_one_for_perfect_ranking_and_zero_for_miss():
    assert ndcg_at_k(["a", "b", "x"], {"a", "b"}, 3) == pytest.approx(1.0)
    assert ndcg_at_k(["x", "y"], {"a"}, 2) == 0.0


def test_bootstrap_ci_contains_mean_and_is_reproducible():
    vals = [1, 0, 1, 1, 0, 1, 1, 1, 0, 1]
    m, lo, hi = bootstrap_ci(vals, seed=1)
    assert lo <= m <= hi and m == pytest.approx(0.7)
    assert bootstrap_ci(vals, seed=1) == (m, lo, hi)
    assert bootstrap_ci([1.0] * 8) == (1.0, 1.0, 1.0)         # aucune variance -> IC réduit
    assert bootstrap_ci([]) == (0.0, 0.0, 0.0)


def test_auc_and_threshold():
    assert auc_roc([0.9, 0.8], [0.1, 0.2]) == 1.0
    assert auc_roc([0.1], [0.9]) == 0.0
    assert auc_roc([0.5], [0.5]) == 0.5
    t, j = best_threshold([0.9, 0.8, 0.7], [0.3, 0.2, 0.75])
    assert 0.7 <= t <= 0.8 and j > 0.5


def test_line_prf():
    assert line_prf([3], [3]) == (1.0, 1.0, 1.0)
    assert line_prf([3, 4], [3]) == (0.5, 1.0, pytest.approx(2 / 3))
    assert line_prf([], [3]) == (0.0, 0.0, 0.0)
    assert line_prf([], []) == (1.0, 1.0, 1.0)


def test_concept_coverage_accepts_variants_and_ignores_accents():
    text = "Il faut vérifier que la valeur n'est pas None avant d'appeler get()."
    assert concept_coverage(text, [["none"], ["verifier", "tester"], ["boucle"]]) == pytest.approx(2 / 3)
    assert concept_coverage("n'importe quoi", []) == 1.0


def test_groundedness_bounds():
    assert groundedness("range borne boucle", "la boucle range jusqu'à la borne") == 1.0
    assert groundedness("zzz yyy", "range borne") == 0.0
    assert groundedness("", "x") == 0.0
