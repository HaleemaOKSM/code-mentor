"""Garde-fous sur les DONNÉES : corpus et jeux d'évaluation doivent rester cohérents.

Ces tests échouent si, en ajoutant une fiche ou une question, on casse une référence
(fiche attendue inexistante, ligne fautive hors du code, fiche sans aucune question...).
"""
import json
from collections import Counter

import pytest

from rag.config import settings
from rag.evaluation.common import load_json
from rag.loader import load_documents
from rag.schemas import LABELS

CORPUS_STEMS = {d.doc_id for d in load_documents(settings.corpus_dir)}
HAND_WRITTEN = sorted(p for p in settings.corpus_dir.glob("*.md"))        # hors corpus/web/


@pytest.mark.parametrize("path", HAND_WRITTEN, ids=lambda p: p.stem)
def test_hand_written_sheets_have_required_structure(path):
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), "front-matter manquant"
    head = text.split("\n---\n", 1)[0]
    for key in ("title:", "source:", "url:"):
        assert key in head, f"{key} manquant"
    assert text.count("\n## ") >= 2, "au moins 2 sections '## '"
    assert 40 <= len(text.split()) <= 400, "une fiche doit rester courte (un seul sujet)"


@pytest.fixture(scope="module")
def questions():
    return load_json("retrieval_questions.json")


def test_questions_are_well_formed(questions):
    ids = [q["id"] for q in questions]
    assert len(ids) == len(set(ids)), "identifiants de questions en double"
    for q in questions:
        assert q["lang"] in ("fr", "en", "ar") and q["q"].strip()
        assert q["split"] in ("dev", "test", "oos")
        assert (q["split"] == "oos") == (q["expected"] == [])


def test_expected_sheets_exist(questions):
    unknown = {e for q in questions for e in q["expected"]} - CORPUS_STEMS
    assert not unknown, f"fiches attendues introuvables dans le corpus : {sorted(unknown)}"


def test_every_hand_written_sheet_is_covered_by_a_question(questions):
    covered = {e for q in questions for e in q["expected"]}
    missing = {p.stem for p in HAND_WRITTEN} - covered
    assert not missing, f"fiches sans aucune question d'évaluation : {sorted(missing)}"


def test_splits_are_usable(questions):
    counts = Counter(q["split"] for q in questions)
    assert counts["dev"] >= 10 and counts["test"] >= 20 and counts["oos"] >= 5


def test_generation_cases_are_consistent():
    cases = load_json("generation_cases.json")
    assert len({c["id"] for c in cases}) == len(cases)
    for c in cases:
        n_lines = len(c["code"].rstrip("\n").split("\n"))
        assert c["label"] in LABELS and c["label"] != "correct"
        assert c["gold_lines"] and all(1 <= g <= n_lines for g in c["gold_lines"]), c["id"]
        assert c["concepts"] and all(variants for variants in c["concepts"]), c["id"]
        assert c["lang"] in ("fr", "en")
    # chaque classe de défaut est représentée au moins deux fois
    per_label = Counter(c["label"] for c in cases)
    assert all(per_label[l] >= 2 for l in LABELS if l != "correct")
