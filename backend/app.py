"""Serveur FastAPI : WebSocket /ws pour l'avatar, et routes HTTP pour les tests et le débogage.

Lancer : uvicorn app:app --port 8000   (sans --reload si le venv est dans ce dossier)
"""
import asyncio
import json
import os
import shutil
import subprocess

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

import adapters
import services
from agent import call, make_findings, run_session, unavailable
from config import settings
from events import make_test_report, message, reply, reply_error, status
from tools import sandbox, static, tests_gen

app = FastAPI(title="Code Mentor backend")


def size_error(code: str) -> str | None:
    if len(code) > settings.max_chars:
        return f"Code trop volumineux (limite {settings.max_chars} caractères)."
    if len(code.splitlines()) > settings.max_lines:
        return f"Ce code est trop long (limite {settings.max_lines} lignes)."
    return None


def _mode(mock: bool) -> str:
    return "mock" if mock else "réel"


def _docker_ok() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=10).returncode == 0
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Routes HTTP
# ---------------------------------------------------------------------------
@app.get("/")
def root():
    return {"service": "Code Mentor backend", "docs": "/docs", "health": "/api/health",
            "websocket": "/ws"}


@app.get("/api/health")
def health():
    llm = {"mode": _mode(settings.mock_llm)}
    if not settings.mock_llm:
        llm["explication"] = adapters.llm_model_name()
        llm["tests"] = settings.tests_model or llm["explication"]
    if not settings.mock_llm:
        try:
            llm["ollama"] = bool(adapters.llm_client().health())
        except Exception as e:
            llm["ollama"] = False
            llm["error"] = str(e)
    return {
        "status": "ok",
        "docker": _docker_ok(),
        "modules": {
            "model": {"mode": _mode(settings.mock_model), "path": settings.model_path,
                      "file_found": os.path.exists(settings.model_path)},
            "rag": {"mode": _mode(settings.mock_rag), "index_built": adapters.rag_index_built()},
            "llm": llm,
        },
    }


class AnalyzeIn(BaseModel):
    code: str
    question: str = ""
    lang: str = "fr"


@app.post("/api/analyze")
async def analyze(body: AnalyzeIn):
    """Exécute toute la session et renvoie la liste complète des événements."""
    events: list[dict] = []

    async def emit(ev):
        events.append(ev)

    err = size_error(body.code)
    if err:
        return {"events": [message(reply_error(err)), status("idle")]}
    try:
        await asyncio.wait_for(run_session(body.code, body.question, body.lang, emit, []),
                               timeout=settings.session_timeout_s)
    except asyncio.TimeoutError:
        events.append(message(reply_error("La session a dépassé le temps limite.")))
        events.append(status("idle"))
    return {"events": events}


class ChatIn(BaseModel):
    code: str = ""
    question: str
    lang: str = "fr"
    history: list[dict] = []


@app.post("/api/chat")
async def chat(body: ChatIn):
    """Question de suivi : pas de tests ni de correction, le client renvoie l'historique."""
    err = size_error(body.code)
    if err:
        return reply_error(err)
    st = static.analyze(body.code)
    if not st["syntax_ok"]:
        return reply_error("Le code contient une erreur de syntaxe.", st["error"])
    try:
        cls = await call(services.classify, body.code)
    except Exception as e:
        cls = unavailable(f"{type(e).__name__}: {e}")
    findings = make_findings(cls, st)
    try:
        query = await call(services.build_query, body.question, findings, body.history)
        docs = await call(services.retrieve, query)
    except Exception:
        docs = []
    try:
        out = await call(services.explain, body.code, findings, docs, body.history,
                         body.lang, None, body.question)
    except Exception as e:
        out = reply("Je n'arrive pas à répondre pour le moment.", f"Erreur : {e}",
                    [], "idle", "concerned", [])
    return out


class TestsIn(BaseModel):
    code: str
    tests: str


@app.post("/api/tests/run")
def run_tests(body: TestsIn):
    """Exécute des tests fournis par le client, dans la sandbox. Renvoie un rapport d'exécution."""
    err = size_error(body.code)
    if err:
        return {"error": err}
    if len(body.tests) > 20000:
        return {"error": "Tests trop volumineux (limite 20000 caractères)."}
    if not tests_gen.is_valid_tests(body.tests):
        return {"error": "Les tests doivent contenir une fonction test_ et importer depuis solution."}
    return make_test_report(sandbox.run_pytest(body.code, body.tests, settings.sandbox_timeout_s))


@app.post("/api/reset")
def reset():
    """Sans effet : l'historique vit par connexion WebSocket. Gardé pour compatibilité."""
    return {"ok": True, "note": "l'historique est propre à chaque connexion WebSocket"}


# ---------------------------------------------------------------------------
# WebSocket : une connexion = une session avec son propre historique
# ---------------------------------------------------------------------------
@app.websocket("/ws")
async def ws(sock: WebSocket):
    await sock.accept()
    history: list[dict] = []

    async def emit(ev):
        await sock.send_json(ev)

    try:
        while True:
            try:
                msg = await sock.receive_json()
            except json.JSONDecodeError:
                await emit(message(reply_error("Message illisible : JSON attendu.")))
                await emit(status("idle"))
                continue

            if msg.get("type") != "submit":
                await emit(message(reply_error("Type de message inconnu.")))
                await emit(status("idle"))
                continue

            code = msg.get("code", "")
            err = size_error(code)
            if err:
                await emit(message(reply_error(err)))
                await emit(status("idle"))
                continue

            try:
                await asyncio.wait_for(
                    run_session(code, msg.get("question", ""), msg.get("lang", "fr"), emit, history),
                    timeout=settings.session_timeout_s)
            except asyncio.TimeoutError:
                await emit(message(reply_error("La session a dépassé le temps limite.")))
                await emit(status("idle"))
    except WebSocketDisconnect:
        pass
