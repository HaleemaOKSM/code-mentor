"""Routes HTTP du backend."""
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_racine_indique_les_routes():
    r = client.get("/")
    assert r.status_code == 200 and r.json()["health"] == "/api/health"


def test_health_decrit_les_modules():
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert set(body["modules"]) == {"model", "rag", "llm"}


def test_analyze_renvoie_des_evenements():
    r = client.post("/api/analyze", json={"code": "x = 1\n", "question": "", "lang": "fr"})
    events = r.json()["events"]
    assert events[-1] == {"type": "status", "state": "idle"}


def test_analyze_refuse_le_code_trop_long():
    r = client.post("/api/analyze", json={"code": "x = 1\n" * 5000})
    assert any(e["type"] == "message" for e in r.json()["events"])


def test_tests_run_refuse_des_tests_invalides():
    r = client.post("/api/tests/run", json={"code": "x = 1", "tests": "pas des tests"})
    assert "error" in r.json()


def test_chat_repond_sans_tests():
    r = client.post("/api/chat", json={"code": "def f(:", "question": "pourquoi ?", "lang": "fr"})
    assert r.status_code == 200 and "speech" in r.json()
