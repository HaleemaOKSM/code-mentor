"""Infrastructure de test.

- Force les modules mock pour que les tests soient rapides et hors-ligne.
  Les tests de vrais modules sont dans test_real_modules.py (RUN_REAL=1).
- Saute les tests Docker si Docker est absent.
"""
import os
import shutil
import subprocess

os.environ["MOCK_MODEL"] = "1"
os.environ["MOCK_RAG"] = "1"
os.environ["MOCK_LLM"] = "1"

import pytest  # noqa: E402


def _docker_ok() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=15).returncode == 0
    except Exception:
        return False


DOCKER_OK = _docker_ok()
REAL_OK = os.getenv("RUN_REAL") == "1"


def pytest_collection_modifyitems(config, items):
    skip_docker = pytest.mark.skip(reason="Docker indisponible : lance Docker Desktop")
    skip_real = pytest.mark.skip(reason="tests réels désactivés : RUN_REAL=1 pour les lancer")
    for item in items:
        if "docker" in item.keywords and not DOCKER_OK:
            item.add_marker(skip_docker)
        if "real" in item.keywords and not REAL_OK:
            item.add_marker(skip_real)
