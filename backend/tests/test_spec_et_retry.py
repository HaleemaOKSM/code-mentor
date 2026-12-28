"""Les tests sont générés à partir de la spécification (sans le corps), avec une tentative de plus
si le défaut signalé n'est pas détecté. Tout hors ligne : LLM et sandbox sont simulés."""
import asyncio

import agent
import services
from tools import sandbox, tests_gen

BUGGY = "def somme(n):\n    total = 0\n    for i in range(n + 1):\n        total += i\n    return total\n"
CLS = {"label": "wrong_operator", "suspect_lines": [{"line": 3, "score": 0.035}]}


def test_le_prompt_ne_contient_pas_le_corps_de_la_fonction():
    prompt = tests_gen.build_test_prompt(BUGGY, ["somme"], CLS, "fr", "pourquoi ?")
    assert "total += i" not in prompt and "range(n + 1)" not in prompt
    assert "def somme(n):" in prompt


def test_signatures_gardent_la_docstring():
    code = 'def f(a, b=2):\n    """Additionne a et b."""\n    return a + b\n'
    sig = tests_gen.signatures(code)
    assert "def f(a, b=2):" in sig and "Additionne a et b." in sig and "return" not in sig


def test_retry_quand_les_tests_ne_detectent_pas_le_defaut(monkeypatch):
    passent = "from solution import somme\n\ndef test_a():\n    assert somme(1) == 1\n"
    echouent = "from solution import somme\n\ndef test_b():\n    assert somme(5) == 15\n"
    proposed = iter([passent, echouent])
    monkeypatch.setattr(services, "generate_tests", lambda code, cls, lang, q="": next(proposed))

    def fake_run(code, tests, timeout=15):
        failed = 1 if "== 15" in tests else 0
        return {"executed": True, "passed": 1 - failed, "failed": failed, "exit_code": failed,
                "log": "", "sha256": "x" * 64}
    monkeypatch.setattr(sandbox, "run_pytest", fake_run)

    tests, rep = asyncio.run(agent.generate_and_run(BUGGY, CLS, "fr", "pourquoi ?"))
    assert rep["failed"] == 1 and "== 15" in tests


def test_pas_de_retry_si_le_code_est_declare_correct(monkeypatch):
    calls = []
    monkeypatch.setattr(services, "generate_tests", lambda *a, **k: calls.append(1) or
                        "from solution import somme\n\ndef test_a():\n    assert somme(1) == 1\n")
    monkeypatch.setattr(sandbox, "run_pytest", lambda code, tests, timeout=15: {
        "executed": True, "passed": 1, "failed": 0, "exit_code": 0, "log": "", "sha256": "x" * 64})
    asyncio.run(agent.generate_and_run(BUGGY, {"label": "correct"}, "fr", ""))
    assert len(calls) == 1
