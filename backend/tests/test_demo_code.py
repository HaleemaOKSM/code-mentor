"""Le code de démonstration doit être RÉELLEMENT faux, et sa version corrigée doit passer.

Sans cette garantie, la démo peut annoncer une correction pour un code qui était juste."""
from pathlib import Path

DEMO = Path(__file__).resolve().parent.parent / "demo"


def _load(name):
    ns = {}
    exec((DEMO / name).read_text(encoding="utf-8"), ns)
    return ns["somme"]


def test_code_de_demo_est_faux_selon_sa_docstring():
    assert _load("somme_bug.py")(3) != 6


def test_version_corrigee_respecte_la_docstring():
    f = _load("somme_fixed.py")
    assert f(3) == 6 and f(5) == 15 and f(0) == 0
