"""Couche 5 : boucle complète vérifiée par preuve (Docker requis).

Le LLM est simulé : il écrit un test juste et propose le bon correctif.
On vérifie que la correction n'est acceptée qu'après re-exécution réussie.
"""
import asyncio

import pytest

import mocks
from agent import run_session

BUGGY = "def somme(n):\n    return sum(range(n))\n"      # somme(3) = 3, attendu 6
FIXED = "def somme(n):\n    return sum(range(n + 1))\n"
TESTS = "from solution import somme\n\ndef test_somme_3():\n    assert somme(3) == 6\n"


def fake_llm(messages, kind):
    return {"tests": TESTS} if kind == "tests" else {"patched_code": FIXED}


@pytest.mark.docker
def test_correction_acceptee_seulement_apres_preuve(monkeypatch):
    monkeypatch.setattr(mocks, "llm_json", fake_llm)
    events = []

    async def emit(ev):
        events.append(ev)

    asyncio.run(run_session(BUGGY, "pourquoi ?", "fr", emit, []))

    reports = [e for e in events if e["type"] == "test_report"]
    assert reports[0]["executed"] and reports[0]["failed"] == 1      # avant : échec réel
    fixes = [e for e in events if e["type"] == "fix"]
    assert fixes and not fixes[0].get("skipped")
    assert "+    return sum(range(n + 1))" in fixes[0]["diff"]
    assert reports[-1]["executed"] and reports[-1]["passed"] == 1 and reports[-1]["failed"] == 0
    assert "passent" in [e for e in events if e["type"] == "message"][-1]["speech"]
    assert events[-1] == {"type": "status", "state": "idle"}


@pytest.mark.docker
def test_correction_rejetee_si_tests_restent_rouges(monkeypatch):
    monkeypatch.setattr(mocks, "llm_json",
                        lambda m, kind: {"tests": TESTS} if kind == "tests"
                        else {"patched_code": "def somme(n):\n    return 0\n"})
    events = []

    async def emit(ev):
        events.append(ev)

    asyncio.run(run_session(BUGGY, "", "fr", emit, []))
    last_msg = [e for e in events if e["type"] == "message"][-1]
    assert "passent" not in last_msg["speech"]
    assert "échoue encore" in last_msg["speech"]
