"""Utilitaires partagés par les scripts d'évaluation."""
from __future__ import annotations

import json
from pathlib import Path

from ..config import settings
from ..embeddings import get_embedder
from ..index import build_index
from ..loader import chunk_corpus, corpus_fingerprint, load_documents
from ..retriever import Retriever

DATA_DIR = Path(__file__).resolve().parent / "data"


def build_eval_retriever(embedder_name: str, *, rrf_k: int | None = None,
                         candidates: int | None = None, max_per_doc: int = 10):
    """Construit index + retriever EN MÉMOIRE (l'évaluation ne dépend pas de rag/store).

    `max_per_doc` est grand pour que le classement au niveau fiche ne soit pas
    tronqué par le filtre de diversité (réservé à la production).
    """
    docs = load_documents(settings.corpus_dir)
    chunks = chunk_corpus(docs, settings.chunk_words, settings.chunk_overlap)
    embedder = get_embedder(embedder_name)
    index = build_index(chunks, embedder, fingerprint=corpus_fingerprint(docs),
                        chunk_words=settings.chunk_words, chunk_overlap=settings.chunk_overlap)
    retriever = Retriever(index, embedder, rrf_k=rrf_k or settings.rrf_k,
                          candidates=candidates or settings.candidates, max_per_doc=max_per_doc)
    return retriever, docs


def load_json(name: str):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def save_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=float), encoding="utf-8")
