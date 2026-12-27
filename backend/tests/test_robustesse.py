"""Couche 4 : robustesse. Chaque cas répond sans planter ni bloquer la connexion."""
import pytest
from fastapi.testclient import TestClient

import mocks
from app import app
from helpers import collect

CAS = {
    "code_vide": "",
    "syntaxe_invalide": "def f(:\n  return\n",
    "code_enorme": "x = 1\n" * 5000,
    "question_hors_sujet": "x = 1\n",
}


@pytest.mark.parametrize("nom", list(CAS))
def test_robustesse_ne_plante_pas(nom):
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "submit", "code": CAS[nom],
                      "question": "Quel temps fait-il ?", "lang": "fr"})
        evs = collect(ws)
    assert evs[-1] == {"type": "status", "state": "idle"}


def test_json_invalide_ne_coupe_pas_la_connexion():
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws:
        ws.send_text("pas du json")
        collect(ws)
        ws.send_json({"type": "submit", "code": "x = 1\n", "lang": "fr"})
        evs = collect(ws)
    assert any(e["type"] == "message" for e in evs)


def test_type_inconnu_repond_proprement():
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "bidule"})
        evs = collect(ws)
    assert evs[-1]["state"] == "idle"


@pytest.mark.docker
def test_test_qui_boucle_ne_bloque_pas(monkeypatch):
    loop = "from solution import f\n\ndef test_loop():\n    while True:\n        pass\n"
    monkeypatch.setattr(mocks, "llm_json", lambda messages, kind: {"tests": loop})
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "submit", "code": "def f(n):\n    return n\n", "question": "", "lang": "fr"})
        evs = collect(ws, max_events=500)
    reports = [e for e in evs if e["type"] == "test_report"]
    assert any("Timeout" in r["log"] for r in reports)
    assert evs[-1] == {"type": "status", "state": "idle"}
