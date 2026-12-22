"""Construit et sauvegarde l'index du corpus.

Usage (depuis la racine du dépôt) :
    python -m rag.ingest                       # modèle E5 multilingue (réel)
    python -m rag.ingest --embedder hashing    # embedder de test, hors-ligne
"""
from __future__ import annotations

import argparse
import statistics

from .config import settings
from .embeddings import get_embedder
from .index import build_index, save_index
from .loader import chunk_corpus, corpus_fingerprint, load_documents


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--embedder", default=settings.embed_model)
    ap.add_argument("--chunk-words", type=int, default=settings.chunk_words)
    ap.add_argument("--chunk-overlap", type=int, default=settings.chunk_overlap)
    args = ap.parse_args()

    docs = load_documents(settings.corpus_dir)
    if not docs:
        raise SystemExit(f"Aucune fiche .md dans {settings.corpus_dir}")
    chunks = chunk_corpus(docs, args.chunk_words, args.chunk_overlap)
    lengths = [len(c.text.split()) for c in chunks]

    print(f"Corpus : {len(docs)} fiches -> {len(chunks)} chunks "
          f"(mots/chunk : min {min(lengths)}, médiane {statistics.median(lengths):.0f}, max {max(lengths)})")
    print(f"Embeddings avec : {args.embedder} ...")
    index = build_index(chunks, get_embedder(args.embedder), fingerprint=corpus_fingerprint(docs),
                        chunk_words=args.chunk_words, chunk_overlap=args.chunk_overlap)
    save_index(index, settings.index_dir)
    print(f"Index écrit dans {settings.index_dir} "
          f"(dim={index.meta['dim']}, {index.meta['build_seconds']} s)")


if __name__ == "__main__":
    main()
