"""Exécution pytest isolée dans Docker : pas de réseau, mémoire et CPU limités, arrêt au timeout."""
import hashlib
import re
import subprocess
import tempfile
import uuid
from pathlib import Path

IMAGE = "mentor-sandbox"


def run_pytest(code: str, tests: str, timeout: int = 15) -> dict:
    name = f"sbx-{uuid.uuid4().hex[:12]}"
    with tempfile.TemporaryDirectory() as d:
        Path(d, "solution.py").write_text(code, encoding="utf-8")
        Path(d, "test_solution.py").write_text(tests, encoding="utf-8")
        cmd = ["docker", "run", "--rm", "--name", name, "--network", "none",
               "--memory", "256m", "--cpus", "0.5", "--pids-limit", "64",
               "--read-only", "--tmpfs", "/tmp",
               "-v", f"{d}:/work:ro", "-w", "/work", IMAGE,
               "python", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider"]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
            return {"executed": True, "passed": 0, "failed": 0, "exit_code": -1,
                    "log": "Timeout : exécution interrompue", "sha256": ""}
        except FileNotFoundError:
            return {"executed": False, "passed": 0, "failed": 0, "exit_code": 127,
                    "log": "Docker introuvable sur cette machine", "sha256": ""}
    log = p.stdout + p.stderr
    m_pass = re.search(r"(\d+) passed", log)
    m_fail = re.search(r"(\d+) failed", log)
    # returncode 0 ou 1 = pytest a bien tourné ; 125/126/127 = erreur Docker
    return {"executed": p.returncode in (0, 1),
            "passed": int(m_pass.group(1)) if m_pass else 0,
            "failed": int(m_fail.group(1)) if m_fail else 0,
            "exit_code": p.returncode, "log": log,
            "sha256": hashlib.sha256(log.encode()).hexdigest()}
