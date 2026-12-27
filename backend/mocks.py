"""Faux modules (développement). Mêmes signatures que les vrais, sans modèle, index ni Ollama."""
import re


def classify_defect(code: str) -> dict:
    return {"label": "off_by_one", "confidence": 0.9, "probs": {}, "abstain": False,
            "suspect_lines": [{"line": 4, "score": 0.7}]}


def build_query(question, findings, history) -> str:
    label = (findings.get("cls") or {}).get("label", "")
    return f"{label} {question}".strip()


def retrieve(query: str, k: int = 4) -> list[dict]:
    return [{"id": "off_by_one#0", "doc_id": "off_by_one", "title": "Erreur d'indice (off-by-one)",
             "source": "Fiche maison", "url": "", "score": 0.8,
             "text": "range(n) s'arrête à n-1. Utiliser range(n + 1) dépasse la fin."}][:k]


def explain(code, findings, docs, history=None, lang="fr", test_report=None, question="") -> dict:
    suspects = [s["line"] for s in (findings.get("cls") or {}).get("suspect_lines", [])]
    return {"speech": "Regarde la ligne indiquée : la boucle va un cran trop loin.",
            "display_md": "`range(n + 1)` dépasse le dernier indice.",
            "highlight_lines": suspects[:1], "gesture": "point" if suspects else "explain",
            "emotion": "concerned", "sources": [d["id"] for d in docs][:1]}


def llm_json(messages: list[dict], kind: str) -> dict:
    """Faux LLM. kind = 'tests' ou 'fix'. Le test généré vérifie seulement que la fonction existe."""
    user = messages[-1]["content"]
    if kind == "tests":
        m = re.search(r"FONCTIONS: (.+)", user)
        name = m.group(1).split(",")[0].strip() if m else "f"
        return {"tests": f"from solution import {name}\n\ndef test_existe():\n    assert callable({name})\n"}
    return {}   # le mock ne propose aucune correction
