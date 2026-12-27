"""Point d'entrée unique du backend.

Chaque module est réel (adapters) ou mock (mocks), selon MOCK_MODEL, MOCK_RAG, MOCK_LLM.
Le reste du backend (agent, WebSocket, API) ne voit jamais la différence.
"""
from config import settings
from tools import tests_gen
import adapters
import mocks


def _llm_json(messages: list[dict], kind: str) -> dict:
    if settings.mock_llm:
        return mocks.llm_json(messages, kind)
    return adapters.llm_client().chat_json(messages)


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
def generate_tests(code: str, cls: dict, lang: str) -> str | None:
    names = tests_gen.function_names(code)
    if not names:
        return None
    prompt = tests_gen.build_test_prompt(code, names, cls, lang)
    for _ in range(2):
        out = _llm_json(tests_gen.messages(tests_gen.SYSTEM_TESTS, prompt), "tests")
        src = tests_gen.extract_tests(out)
        if src and tests_gen.is_valid_tests(src):
            return src
    return None


def propose_fix(code: str, cls: dict, before: dict, tests: str, lang: str) -> str | None:
    names = tests_gen.function_names(code)
    prompt = tests_gen.build_fix_prompt(code, names, cls, before, tests, lang)
    out = _llm_json(tests_gen.messages(tests_gen.SYSTEM_FIX, prompt), "fix")
    return tests_gen.extract_fix(out, code, names)
