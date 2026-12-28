"""Workflow de l'agent, étape par étape :

analyse statique -> classification (Chaimae) -> documentation (Latifa) -> tests générés
-> exécution de la base -> explication (Latifa) -> correction -> re-exécution -> verdict

Chaque étape émet un événement du contrat. Une étape en échec ne tue pas la session :
elle est signalée (tool_result avec `error`) et le flux continue quand c'est possible.
Règle : le verdict final est calculé par code à partir des rapports réels, jamais par le LLM.
"""
import asyncio
import re

from config import settings
from events import (fix, fix_skipped, make_test_report, message, reply, reply_error,
                    status, tool_result)
from guard import guard_claims
from tools import sandbox, static
from tools.fix import make_diff
import services

MAX_ALERTS = 10
MAX_HISTORY = 20

# Métadonnées qu'un petit LLM recopie parfois dans display_md (gesture: point, sources: ...).
META_LINE = re.compile(r"^\s*(gesture|emotion|sources|highlight_lines)\s*:.*$", re.I | re.M)


def strip_meta(display_md: str) -> str:
    return META_LINE.sub("", display_md or "").strip()


async def call(fn, *args):
    """Exécute une fonction bloquante (Ollama, Docker, modèle) hors de la boucle d'événements."""
    return await asyncio.to_thread(fn, *args)


def unavailable(error: str) -> dict:
    return {"label": "unavailable", "confidence": 0.0, "probs": {}, "abstain": True,
            "suspect_lines": [], "error": error}


def make_findings(cls: dict, static_res: dict) -> dict:
    return {"cls": cls, "static": (static_res.get("issues") or [])[:MAX_ALERTS]}


def verdict(before: dict, after: dict) -> dict:
    if after["executed"] and after["failed"] == 0 and after["passed"] > 0:
        out = reply(f"Après correction, les {after['passed']} tests passent.",
                    f"Avant : {before['failed']} échec(s). Après : {after['passed']} réussi(s), "
                    "0 échec. La preuve est le rapport d'exécution.",
                    [], "nod", "happy", [])
    elif after["executed"] and after["failed"] > 0:
        out = reply(f"Le code corrigé échoue encore à {after['failed']} test(s). "
                    "Je ne valide pas cette correction.",
                    "Le rapport d'exécution montre les échecs restants.", [], "think", "concerned", [])
    else:
        out = reply("Je n'ai pas pu vérifier la correction.",
                    "L'exécution des tests n'a pas abouti.", [], "think", "concerned", [])
    return guard_claims(out, after)


async def generate_and_run(code: str, cls: dict, lang: str, question: str):
    """Génère les tests, les exécute sur le code de l'élève, et renvoie (tests, rapport).

    Si Chaimae signale un défaut mais que les tests passent tous, les tests ne détectent pas
    le bug : on tente une génération de plus, et on ne garde que des tests qui échouent.
    """
    async def attempt():
        try:
            return await call(services.generate_tests, code, cls, lang, question), None
        except Exception as e:
            return None, f"{type(e).__name__}: {e}"

    tests, gen_error = await attempt()
    if tests is None:
        return None, {"executed": False, "passed": 0, "failed": 0, "exit_code": None, "sha256": "",
                      "log": f"Aucun test valide généré. {gen_error or ''}".strip()}

    before = await call(sandbox.run_pytest, code, tests, settings.sandbox_timeout_s)
    if before["executed"] and before["failed"] == 0 and cls.get("label") != "correct":
        retry, _ = await attempt()
        if retry and retry != tests:
            rep2 = await call(sandbox.run_pytest, code, retry, settings.sandbox_timeout_s)
            if rep2["executed"] and rep2["failed"] > 0:
                return retry, rep2
    return tests, before


async def run_session(code: str, question: str, lang: str, emit, history: list[dict] | None = None):
    history = [] if history is None else history

    # 1. Analyse statique (syntaxe d'abord : inutile d'aller plus loin si elle est invalide)
    await emit(status("thinking", "static_analysis"))
    st = static.analyze(code)
    if not st["syntax_ok"]:
        await emit(message(reply_error("Le code contient une erreur de syntaxe.", st["error"])))
        await emit(status("idle"))
        return

    # 2. Classification (Chaimae)
    await emit(status("thinking", "classify"))
    try:
        cls = await call(services.classify, code)
    except Exception as e:
        cls = unavailable(f"{type(e).__name__}: {e}")
    await emit(tool_result("classify_defect", cls))
    findings = make_findings(cls, st)

    # 3. Documentation (Latifa)
    await emit(status("thinking", "docs"))
    try:
        query = await call(services.build_query, question, findings, history)
        docs = await call(services.retrieve, query)
        await emit(tool_result("retrieve", {"count": len(docs), "ids": [d["id"] for d in docs]}))
    except Exception as e:
        docs = []
        await emit(tool_result("retrieve", {"count": 0, "error": f"{type(e).__name__}: {e}"}))

    # 4. Tests générés (LLM) puis exécution de la base dans la sandbox
    await emit(status("thinking", "tests"))
    tests, before = await generate_and_run(code, cls, lang, question)
    await emit(make_test_report(before))

    # 5. Explication (Latifa), avec le rapport réel des tests
    await emit(status("thinking", "explain"))
    try:
        out = await call(services.explain, code, findings, docs, history, lang, before, question)
    except Exception as e:
        out = reply("Je n'arrive pas à formuler l'explication pour le moment.",
                    f"Erreur : {type(e).__name__}: {e}", [], "idle", "concerned", [])
    out["display_md"] = strip_meta(out.get("display_md", ""))
    out = guard_claims(out, before)
    history.append({"role": "user", "content": question or "Relis mon code."})
    history.append({"role": "assistant", "content": out.get("speech", "")})
    del history[:-MAX_HISTORY]
    await emit(message(out))

    # 6. Correction, vérifiée par re-exécution des mêmes tests
    if tests is None or not before["executed"]:
        await emit(fix_skipped(code, "Tests non exécutés : la correction ne peut pas être vérifiée."))
    elif before["failed"] == 0:
        await emit(fix_skipped(code, "Aucun test en échec : rien à corriger d'après les tests."))
    else:
        await emit(status("thinking", "fix"))
        try:
            patched = await call(services.propose_fix, code, cls, before, tests, lang)
        except Exception:
            patched = None
        if not patched:
            await emit(fix_skipped(code, "Aucune correction valide n'a été proposée."))
        else:
            await emit(fix({"patched_code": patched, "diff": make_diff(code, patched)}))
            after = await call(sandbox.run_pytest, patched, tests, settings.sandbox_timeout_s)
            await emit(make_test_report(after))
            await emit(message(verdict(before, after)))

    await emit(status("idle"))
