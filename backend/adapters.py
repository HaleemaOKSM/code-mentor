"""Adaptateurs vers les modules réels de l'équipe. Aucun de leurs fichiers n'est modifié.

- Chaimae : model/defect_model/predict.py (classe Detector)  -> classify_defect()
- Latifa  : rag/retriever.py, rag/mentor.py, rag/llm.py     -> retrieve(), explain(), LLM

Ce fichier traduit leurs formats vers le contrat du backend.
"""
import sys
from functools import lru_cache

from config import MODEL_DIR, RAG_DIR, ROOT_DIR, settings

# Chaimae ne prédit pas les mêmes libellés que la base documentaire de Latifa.
# Les classes sans équivalent (wrong_variable) restent telles quelles : aucune fiche ne leur correspond.
MODEL_TO_RAG_LABEL = {
    "wrong_comparison": "wrong_condition",
    "wrong_logic": "wrong_condition",
}


def _ensure_on_path(path) -> None:
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


# ---------------------------------------------------------------------------
# Chaimae : classification et lignes suspectes
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _detector():
    _ensure_on_path(MODEL_DIR)
    from predict import Detector   # module de Chaimae
    return Detector(settings.model_path)


def classify_defect(code: str) -> dict:
    """Traduit Detector.analyze() vers le contrat classify_defect(code) -> dict."""
    r = _detector().analyze(code)
    if r.get("status") == "syntax_error":
        return {"label": "syntax_error", "confidence": 1.0, "probs": {}, "abstain": False,
                "suspect_lines": [], "error": {"line": r.get("line"), "message": r.get("message")}}

    p = float(r["defect_probability"])
    if r["is_defective"]:
        label = r["defect_type"]
        confidence = float(r.get("type_confidence") or 0.0)
    else:
        label = "correct"
        confidence = round(1.0 - p, 3)

    return {
        "label": label,
        "confidence": confidence,
        "probs": {},   # Detector ne renvoie pas les probabilités par classe
        "abstain": settings.abstain_low <= p <= settings.abstain_high,
        "suspect_lines": [{"line": s["line"], "score": s["score"]}
                          for s in r.get("suspicious_lines", [])],
    }


def to_rag_findings(findings: dict) -> dict:
    """Renomme les libellés de Chaimae vers ceux que Latifa connaît (sans perdre l'original)."""
    cls = dict(findings.get("cls") or {})
    label = cls.get("label")
    if label in MODEL_TO_RAG_LABEL:
        cls["model_label"] = label
        cls["label"] = MODEL_TO_RAG_LABEL[label]
    return {"cls": cls, "static": list(findings.get("static") or [])}


# ---------------------------------------------------------------------------
# Latifa : documentation, explication, LLM
# ---------------------------------------------------------------------------
def build_query(question: str, findings: dict, history: list[dict]) -> str:
    _ensure_on_path(ROOT_DIR)
    from rag.mentor import build_query as _build_query
    return _build_query(question, findings, history)


def retrieve(query: str, k: int) -> list[dict]:
    _ensure_on_path(ROOT_DIR)
    from rag.retriever import retrieve as _retrieve
    return _retrieve(query, k=k)


def explain(code, findings, docs, history, lang, test_report, question) -> dict:
    _ensure_on_path(ROOT_DIR)
    from rag.mentor import explain as _explain
    return _explain(code, findings, docs, history, lang, test_report, question)


@lru_cache(maxsize=1)
def llm_client():
    """Client de l'explication (même modèle que Latifa a évalué : LLM_MODEL)."""
    _ensure_on_path(ROOT_DIR)
    from rag.llm import OllamaClient   # client Ollama de Latifa
    return OllamaClient()


@lru_cache(maxsize=1)
def tests_llm_client():
    """Client de génération de tests et de correctifs (TESTS_LLM_MODEL, sinon le même modèle)."""
    _ensure_on_path(ROOT_DIR)
    from rag.llm import OllamaClient
    return OllamaClient(model=settings.tests_model or None)


def llm_model_name() -> str:
    _ensure_on_path(ROOT_DIR)
    from rag.config import settings as rag_settings
    return rag_settings.llm_model


def rag_index_built() -> bool:
    return (RAG_DIR / "store").exists()
