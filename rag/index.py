"""Index vectoriel persistant (numpy) : construction, sauvegarde, chargement.

Choix d'ingénierie : pour un corpus de quelques centaines de chunks, une recherche
EXACTE par produit matriciel (N x d) prend quelques microsecondes. Un index
approximatif (FAISS/HNSW) n'apporterait que de la complexité et une perte de rappel.
L'interface `Index` isole ce choix : passer à FAISS ou ChromaDB ne toucherait que ce fichier.

Fichiers écrits dans `rag/store/` :
    vectors.npy  matrice float32 (N, d), lignes normalisées
    chunks.json  métadonnées et texte de chaque chunk
    meta.json    modèle d'embedding, empreinte du corpus, paramètres de découpage
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from .embeddings import Embedder
from .loader import Chunk

INDEX_FORMAT_VERSION = 1


@dataclass
class Index:
    chunks: list[Chunk]
    vectors: np.ndarray
    meta: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if len(self.chunks) != len(self.vectors):
            raise ValueError("Nombre de chunks différent du nombre de vecteurs")


def build_index(chunks: list[Chunk], embedder: Embedder, *, fingerprint: str = "",
                chunk_words: int = 0, chunk_overlap: int = 0) -> Index:
    """Calcule les embeddings de tous les chunks et assemble l'index."""
    t0 = time.perf_counter()
    vectors = embedder.encode_passages([c.index_text for c in chunks]).astype(np.float32)
    meta = {
        "format_version": INDEX_FORMAT_VERSION,
        "embedder": embedder.name,
        "dim": int(vectors.shape[1]) if len(vectors) else 0,
        "n_chunks": len(chunks),
        "corpus_fingerprint": fingerprint,
        "chunk_words": chunk_words,
        "chunk_overlap": chunk_overlap,
        "build_seconds": round(time.perf_counter() - t0, 3),
    }
    return Index(chunks, vectors, meta)


def save_index(index: Index, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    np.save(directory / "vectors.npy", index.vectors)
    (directory / "chunks.json").write_text(
        json.dumps([asdict(c) for c in index.chunks], ensure_ascii=False, indent=1), encoding="utf-8")
    (directory / "meta.json").write_text(json.dumps(index.meta, indent=2), encoding="utf-8")


def load_index(directory: Path) -> Index:
    try:
        vectors = np.load(directory / "vectors.npy")
        chunks = [Chunk(**c) for c in json.loads((directory / "chunks.json").read_text(encoding="utf-8"))]
        meta = json.loads((directory / "meta.json").read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise FileNotFoundError(
            f"Index introuvable dans {directory}. Lancez d'abord : python -m rag.ingest") from e
    if meta.get("format_version") != INDEX_FORMAT_VERSION:
        raise ValueError("Format d'index incompatible : relancez python -m rag.ingest")
    return Index(chunks, vectors, meta)
