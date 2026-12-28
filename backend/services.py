"""Point d'entrée unique du backend.

Chaque module est réel (adapters) ou mock (mocks), selon MOCK_MODEL, MOCK_RAG, MOCK_LLM.
Le reste du backend (agent, WebSocket, API) ne voit jamais la différence.
"""
import os
import sys

from config import settings
from tools import tests_gen
import adapters
import mocks


def _llm_json(messages: list[dict], kind: str) -> dict:
    """kind = 'explain' | 'tests' | 'fix'. Tests et correctifs peuvent utiliser un autre modèle."""
    if settings.mock_llm:
        out = mocks.llm_json(messages, kind)
    elif kind in ("tests", "fix"):
        out = adapters.tests_llm_client().chat_json(messages)
    else:
        out = adapters.llm_client().chat_json(messages)
    if os.getenv("DEBUG_LLM") == "1":   # diagnostic : affiche la réponse brute du LLM
        print(f"[LLM {kind}] {out!r}", file=sys.stderr, flush=True)
    return out


# ---- Chaimae --------------------------------------------------------------
def classify(code: str) -> dict:
    return mocks.classify_defect(code) if settings.mock_model else adapters.classify_defect(code)


# ---- Latifa : documentation et explication ---------------------------------
def build_query(question: str, findings: dict, history: list[dict]) -> str:
    f = adapters.to_rag_findings(findings)
    if settings.mock_rag:
        return mocks.build_query(question, f, history)
    return adapters.build_query(question, f, history)


def retrieve(query: str, k: int | None = None) -> list[dict]:
    k = k or settings.rag_k
    return mocks.retrieve(query, k) if settings.mock_rag else adapters.retrieve(query, k)


def explain(code, findings, docs, history, lang, test_report, question) -> dict:
    f = adapters.to_rag_findings(findings)
    if settings.mock_rag:
        return mocks.explain(code, f, docs, history, lang, test_report, question)
    return adapters.explain(code, f, docs, history, lang, test_report, question)


# ---- LLM : tests et correctifs (validés avant usage) -----------------------
def generate_tests(code: str, cls: dict, lang: str, question: str = "") -> str | None:
    names = tests_gen.function_names(code)
    if not names:
        return None
    prompt = tests_gen.build_test_prompt(code, names, cls, lang, question)
    for _ in range(2):
        out = _llm_json(tests_gen.messages(tests_gen.SYSTEM_TESTS, prompt), "tests")
        src = tests_gen.extract_tests(out, code)
        if src and tests_gen.is_valid_tests(src):
            return src
    return None


def propose_fix(code: str, cls: dict, before: dict, tests: str, lang: str) -> str | None:
    names = tests_gen.function_names(code)
    prompt = tests_gen.build_fix_prompt(code, names, cls, before, tests, lang)
    out = _llm_json(tests_gen.messages(tests_gen.SYSTEM_FIX, prompt), "fix")
    return tests_gen.extract_fix(out, code, names)
