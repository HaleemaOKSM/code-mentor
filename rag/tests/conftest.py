"""Fixtures partagées. Les tests n'utilisent NI réseau NI modèle téléchargé :
embedder de hachage + FakeLLM, donc ils tournent partout en quelques secondes.
"""
import sys
from pathlib import Path

import pytest

# Permet `pytest rag/tests` depuis la racine du dépôt sans installer le paquet.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from rag.config import settings  # noqa: E402
from rag.embeddings import HashingEmbedder  # noqa: E402
from rag.index import build_index  # noqa: E402
from rag.loader import chunk_corpus, load_documents  # noqa: E402
from rag.retriever import Retriever  # noqa: E402


@pytest.fixture(scope="session")
def docs():
    return load_documents(settings.corpus_dir)


@pytest.fixture(scope="session")
def retriever(docs):
    emb = HashingEmbedder()
    chunks = chunk_corpus(docs, settings.chunk_words, settings.chunk_overlap)
    return Retriever(build_index(chunks, emb), emb, max_per_doc=2)
