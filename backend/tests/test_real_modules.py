"""Couche 6 : vrais modules de Chaimae et Latifa. Lancer avec RUN_REAL=1.

Ces tests utilisent les vrais modèles et l'index RAG. Ils sautent proprement si une
dépendance manque, et disent exactement laquelle.
"""
import pytest

import adapters
from config import RAG_DIR

BUGGY = "def somme(n):\n    total = 0\n    for i in range(n + 1):\n        total += i\n    return total\n"
CONTRACT_CLS = {"label", "confidence", "probs", "abstain", "suspect_lines"}


@pytest.mark.real
def test_chaimae_classify_respecte_le_contrat():
    c = adapters.classify_defect(BUGGY)
    assert CONTRACT_CLS <= set(c)
    assert isinstance(c["label"], str) and 0.0 <= c["confidence"] <= 1.0
    for s in c["suspect_lines"]:
        assert isinstance(s["line"], int) and 1 <= s["line"] <= len(BUGGY.splitlines())


@pytest.mark.real
def test_latifa_retrieve_respecte_le_contrat():
    if not (RAG_DIR / "store").exists():
        pytest.skip("index absent : lancer `python -m rag.ingest` à la racine du projet")
    docs = adapters.retrieve("erreur d'indice range boucle", 4)
    assert 1 <= len(docs) <= 4
    assert {"id", "title", "text", "score"} <= set(docs[0])


@pytest.mark.real
def test_latifa_explain_respecte_le_contrat():
    if not adapters.llm_client().health():
        pytest.skip("Ollama indisponible ou modèle absent : `ollama serve` puis `ollama pull`")
    cls = adapters.classify_defect(BUGGY)
    findings = adapters.to_rag_findings({"cls": cls, "static": []})
    r = adapters.explain(BUGGY, findings, [], [], "fr", None, "pourquoi le résultat est faux ?")
    assert {"speech", "display_md", "highlight_lines", "gesture", "emotion", "sources"} <= set(r)
    assert set(r["highlight_lines"]) <= {s["line"] for s in cls["suspect_lines"]} or r["highlight_lines"] == []
