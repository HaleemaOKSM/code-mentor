"""Couche 3 : contrat du WebSocket /ws (modules mock)."""
from fastapi.testclient import TestClient

from app import app
from helpers import collect

CODE = "def f(n):\n    return sum(range(n + 1))\n"


def run(code):
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "submit", "code": code, "question": "pourquoi ?", "lang": "fr"})
        return collect(ws)


def test_sequence_complete_du_contrat():
    evs = run(CODE)
    types = [e["type"] for e in evs]
    assert types[0] == "status"
    for t in ("tool_result", "test_report", "message", "fix"):
        assert t in types
    assert evs[-1] == {"type": "status", "state": "idle"}


def test_chaque_message_a_les_champs_du_contrat():
    for e in (x for x in run("x = 1\n") if x["type"] == "message"):
        for champ in ("speech", "display_md", "highlight_lines", "gesture", "emotion", "sources"):
            assert champ in e


def test_speech_sans_markdown():
    for e in (x for x in run("x = 1\n") if x["type"] == "message"):
        assert "`" not in e["speech"] and "**" not in e["speech"]


def test_historique_propre_a_chaque_connexion():
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws1:
        ws1.send_json({"type": "submit", "code": "x = 1\n", "lang": "fr"})
        collect(ws1)
    with client.websocket_connect("/ws") as ws2:
        ws2.send_json({"type": "submit", "code": "x = 1\n", "lang": "fr"})
        evs = collect(ws2)
    assert any(e["type"] == "message" for e in evs)
