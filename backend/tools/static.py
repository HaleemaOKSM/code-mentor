"""Analyse statique : syntaxe (ast) puis ruff, avec les lignes concernées."""
import ast
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def analyze(code: str) -> dict:
    try:
        ast.parse(code)
    except SyntaxError as e:
        return {"syntax_ok": False, "error": f"Ligne {e.lineno} : {e.msg}", "issues": []}
    with tempfile.TemporaryDirectory() as d:
        f = Path(d, "solution.py")
        f.write_text(code, encoding="utf-8")
        p = subprocess.run(
            [sys.executable, "-m", "ruff", "check", "--output-format", "json", "--no-cache", str(f)],
            capture_output=True, text=True, encoding="utf-8", timeout=20)
    try:
        raw = json.loads(p.stdout or "[]")
    except json.JSONDecodeError:
        raw = []
    issues = [{"line": r["location"]["row"], "code": r["code"], "msg": r["message"]} for r in raw]
    return {"syntax_ok": True, "error": None, "issues": issues}
