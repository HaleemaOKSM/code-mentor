"""Démo de bout en bout de la Partie 2 avec un FAUX diagnostic de Chaimae.

Prérequis :  python -m rag.ingest   puis   ollama serve  (modèle déjà téléchargé)
Usage    :  python -m rag.demo
"""
from __future__ import annotations

import json

from .mentor import build_query, explain
from .retriever import retrieve

CODE = """def somme(liste):
    total = 0
    for i in range(len(liste) + 1):
        total += liste[i]
    return total
"""

# Ce que classify_defect() (Chaimae) et l'analyse statique (Siham) fourniront en vrai.
FINDINGS = {
    "cls": {"label": "off_by_one", "confidence": 0.87, "abstain": False,
            "suspect_lines": [{"line": 3, "score": 0.62}]},
    "static": [],
}

if __name__ == "__main__":
    question = "Pourquoi j'ai une IndexError ?"
    query = build_query(question, FINDINGS, history=[])
    docs = retrieve(query)
    print("Requête :", query)
    for d in docs:
        print(f"  [{d['id']}] score={d['score']:.3f}  {d['title']}")
    print(json.dumps(explain(CODE, FINDINGS, docs, question=question), ensure_ascii=False, indent=2))
