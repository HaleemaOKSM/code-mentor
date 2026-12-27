"""Fabrique des événements conformes au contrat (un JSON par étape)."""


def status(state, step=None):
    ev = {"type": "status", "state": state}
    if step:
        ev["step"] = step
    return ev


def tool_result(tool, data):
    return {"type": "tool_result", "tool": tool, "data": data}


def make_test_report(r):
    return {"type": "test_report",
            "executed": r.get("executed", False),
            "passed": r.get("passed", 0), "failed": r.get("failed", 0),
            "exit_code": r.get("exit_code"), "log": r.get("log", ""),
            "sha256": r.get("sha256", "")}


def reply(speech, display_md="", highlight_lines=None, gesture="idle", emotion="neutral", sources=None):
    return {"speech": speech, "display_md": display_md,
            "highlight_lines": list(highlight_lines or []), "gesture": gesture,
            "emotion": emotion, "sources": list(sources or [])}


def reply_error(speech, display_md=""):
    return reply(speech, display_md, [], "idle", "concerned", [])


def message(out):
    return {"type": "message", **out}


def fix(f):
    return {"type": "fix", "patched_code": f["patched_code"], "diff": f.get("diff", "")}


def fix_skipped(code, reason):
    """Correction non proposée : on renvoie le code d'origine, sans diff, avec la raison."""
    return {"type": "fix", "patched_code": code, "diff": "", "skipped": True, "reason": reason}
