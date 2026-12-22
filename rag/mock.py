"""Mocks à donner à Siham dès le jour 1 : mêmes signatures que les vrais modules,
aucune dépendance (ni modèle, ni index, ni Ollama).
"""
from __future__ import annotations


def retrieve(query: str, k: int | None = None, mode: str | None = None) -> list[dict]:
    return [{"id": "off_by_one#0", "doc_id": "off_by_one", "title": "Erreur d'indice (off-by-one)",
             "source": "Fiche maison", "url": "",
             "text": "range(n) s'arrête à n-1. Utiliser range(n + 1) dépasse la fin.",
             "score": 0.8}][: (k or 4)]


def explain(code, findings, docs, history=None, lang="fr", test_report=None, question="") -> dict:
    suspects = [s["line"] for s in (findings.get("cls") or {}).get("suspect_lines", [])]
    return {
        "speech": "Regarde la ligne indiquée : la boucle va un cran trop loin.",
        "display_md": "### Problème\n`range(n + 1)` dépasse le dernier indice.\n\n"
                      "```python\nfor i in range(n):\n    ...\n```",
        "highlight_lines": suspects[:1],
        "gesture": "point" if suspects else "explain",
        "emotion": "concerned",
        "sources": [d["id"] for d in docs][:1],
    }
