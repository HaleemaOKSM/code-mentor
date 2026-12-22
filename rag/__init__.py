"""Partie 2 : base de connaissances, RAG et dialogue pédagogique (Latifa).

API publique (contrat avec le reste de l'équipe) :
    retrieve(query, k=4)                                   -> list[RetrievedDoc]
    explain(code, findings, docs, history, lang, test_report, question) -> MentorReply
    build_query(question, findings, history)               -> str

Les imports sont différés : `import rag` reste instantané, et les modules lourds
(sentence-transformers) ne se chargent qu'au premier appel.
"""
__all__ = ["retrieve", "explain", "build_query"]


def retrieve(*args, **kwargs):
    from .retriever import retrieve as _retrieve
    return _retrieve(*args, **kwargs)


def explain(*args, **kwargs):
    from .mentor import explain as _explain
    return _explain(*args, **kwargs)


def build_query(*args, **kwargs):
    from .mentor import build_query as _build_query
    return _build_query(*args, **kwargs)
