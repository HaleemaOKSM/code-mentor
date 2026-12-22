import pytest

from rag.embeddings import HashingEmbedder
from rag.index import build_index, load_index, save_index
from rag.loader import Document, chunk_document, corpus_fingerprint, parse_document
from rag.retriever import Retriever, _top_indices

import numpy as np


# ------------------------------- loader -------------------------------------
def test_parse_document_reads_front_matter(tmp_path):
    f = tmp_path / "x.md"
    f.write_text("---\ntitle: Mon titre\nsource: S\nurl: http://u\n---\n## A\ntexte", encoding="utf-8")
    d = parse_document(f)
    assert (d.doc_id, d.title, d.source, d.url) == ("x", "Mon titre", "S", "http://u")
    assert d.body.startswith("## A")


def test_chunks_never_mix_sections_and_respect_max_words():
    body = "## A\n" + " ".join(["a"] * 50) + "\n## B\n" + " ".join(["b"] * 50)
    chunks = chunk_document(Document("d", "T", "S", "", body), max_words=30, overlap=5)
    assert all(len(c.text.split()) <= 30 for c in chunks)
    for c in chunks:
        assert not ({"a", "b"} <= set(c.text.replace("## A", "").replace("## B", "").split()))
    assert [c.id for c in chunks] == [f"d#{i}" for i in range(len(chunks))]


def test_chunk_overlap_is_applied():
    words = [f"w{i}" for i in range(100)]
    chunks = chunk_document(Document("d", "T", "S", "", "## S\n" + " ".join(words)), max_words=40, overlap=10)
    first, second = chunks[0].text.split(), chunks[1].text.split()
    assert first[-10:] == second[:10]


def test_chunk_rejects_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_document(Document("d", "T", "S", "", "x"), max_words=10, overlap=10)


def test_real_corpus_is_well_formed(docs):
    assert len(docs) >= 11
    for d in docs:
        assert d.title and d.body, d.doc_id


def test_fingerprint_changes_when_corpus_changes(docs):
    modified = docs[:-1] + [Document(docs[-1].doc_id, "t", "s", "", docs[-1].body + " modifié")]
    assert corpus_fingerprint(docs) != corpus_fingerprint(modified)


# ------------------------------- index ---------------------------------------
def test_index_roundtrip(tmp_path, retriever):
    save_index(retriever.index, tmp_path)
    loaded = load_index(tmp_path)
    assert loaded.chunks == retriever.index.chunks
    assert np.allclose(loaded.vectors, retriever.index.vectors)
    assert loaded.meta["embedder"] == retriever.index.meta["embedder"]


def test_load_index_missing_has_helpful_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="rag.ingest"):
        load_index(tmp_path / "nope")


# ------------------------------- retriever -------------------------------------
def test_top_indices_sorted_and_deterministic():
    s = np.array([0.1, 0.9, 0.5, 0.9, 0.0])
    assert list(_top_indices(s, 3)) == [1, 3, 2]       # ex æquo départagés par l'indice
    assert list(_top_indices(s, 10, positive_only=True)) == [1, 3, 2, 0]


@pytest.mark.parametrize("mode", ["bm25", "dense", "hybrid"])
def test_obvious_queries_find_the_right_sheet(retriever, mode):
    res = retriever.search("argument par défaut mutable liste partagée entre appels", k=3, mode=mode)
    assert "mutable_default" in [r["doc_id"] for r in res]


def test_hybrid_scores_are_normalized(retriever):
    res = retriever.search("IndexError range boucle", k=4, mode="hybrid")
    assert res and all(0 < r["score"] <= 1.0 for r in res)
    assert [r["score"] for r in res] == sorted((r["score"] for r in res), reverse=True)


def test_diversity_cap_limits_chunks_per_document(retriever):
    res = retriever.search("python liste boucle", k=8, mode="dense", max_per_doc=1)
    docs = [r["doc_id"] for r in res]
    assert len(docs) == len(set(docs))


def test_empty_query_and_unknown_mode(retriever):
    assert retriever.search("   ") == []
    with pytest.raises(ValueError):
        retriever.search("x", mode="magic")


def test_search_is_deterministic(retriever):
    a = retriever.search("traceback IndexError", k=4)
    b = retriever.search("traceback IndexError", k=4)
    assert a == b


def test_result_schema(retriever):
    r = retriever.search("pytest assert", k=1)[0]
    assert set(r) == {"id", "doc_id", "title", "source", "url", "text", "score"}
    assert r["id"].startswith(r["doc_id"] + "#")
