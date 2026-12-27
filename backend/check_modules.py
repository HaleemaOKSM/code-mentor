"""Vérifie chaque module (réel ou mock) contre le contrat, AVANT de lancer le backend.

Usage : python check_modules.py
Un [ECHEC] indique le module à corriger. Le backend reste utilisable en mode dégradé.
"""
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

import services  # noqa: E402
from config import settings  # noqa: E402
from tools import sandbox, static  # noqa: E402

SAMPLE = ("def somme(n):\n"
          "    total = 0\n"
          "    for i in range(n + 1):\n"
          "        total += i\n"
          "    return total\n")
QUESTION = "pourquoi le résultat est faux ?"


def mode(flag: bool) -> str:
    return "mock" if flag else "réel"


def step(name, fn):
    start = time.perf_counter()
    try:
        result = fn()
    except Exception as e:
        print(f"[ECHEC] {name} : {type(e).__name__} : {e}")
        return None
    print(f"[OK]    {name} ({time.perf_counter() - start:.1f} s)")
    return result


def main():
    print(f"Modes : modèle={mode(settings.mock_model)}, RAG={mode(settings.mock_rag)}, "
          f"LLM={mode(settings.mock_llm)}\n")

    cls = step("Chaimae  classify_defect", lambda: services.classify(SAMPLE))
    if cls:
        print(f"   label={cls['label']} confiance={cls['confidence']} "
              f"abstention={cls['abstain']} lignes={[s['line'] for s in cls['suspect_lines']]}")
    findings = {"cls": cls or {}, "static": static.analyze(SAMPLE)["issues"]}

    docs = step("Latifa   retrieve", lambda: services.retrieve(
        services.build_query(QUESTION, findings, []))) or []
    if docs:
        print(f"   fiches={[d['id'] for d in docs]}")

    reply = step("Latifa   explain (LLM)", lambda: services.explain(
        SAMPLE, findings, docs, [], "fr", None, QUESTION))
    if reply:
        print(f"   speech={reply['speech']!r}")
        print(f"   highlight_lines={reply['highlight_lines']} sources={reply['sources']}")

    tests = step("LLM      génération de tests", lambda: services.generate_tests(SAMPLE, cls or {}, "fr"))
    if tests:
        print("   tests générés :\n" + "\n".join("     " + l for l in tests.splitlines()))
        rep = step("Sandbox  pytest", lambda: sandbox.run_pytest(SAMPLE, tests))
        if rep:
            print(f"   executed={rep['executed']} passed={rep['passed']} failed={rep['failed']}")

    print("\nTerminé. Consulte aussi GET /api/health une fois le serveur lancé.")


if __name__ == "__main__":
    main()
