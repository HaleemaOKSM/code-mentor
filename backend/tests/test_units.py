"""Couche 1 : unitaires, sans Docker, sans modèle, sans Ollama."""
from events import reply_error
from guard import guard_claims
from tools import tests_gen
from tools.static import analyze


def test_guard_bloque_affirmation_sans_preuve():
    out = {"speech": "Les tests sont passés.", "display_md": "", "emotion": "happy"}
    assert "preuve" in guard_claims(out, None)["speech"]


def test_guard_laisse_passer_avec_preuve():
    out = {"speech": "Les tests sont passés.", "display_md": "", "emotion": "happy"}
    assert guard_claims(out, {"executed": True, "sha256": "abc"})["speech"] == "Les tests sont passés."


def test_analyse_syntaxe_invalide():
    assert analyze("def f(:\n")["syntax_ok"] is False


def test_analyse_detecte_un_probleme():
    res = analyze("import os\n")   # F401 : import inutilisé
    assert res["syntax_ok"] and any(i["code"] == "F401" for i in res["issues"])


def test_analyse_code_propre():
    assert analyze("x = 1\n")["issues"] == []


def test_fonctions_du_code():
    assert tests_gen.function_names("def a():\n    pass\ndef b(x):\n    return x\n") == ["a", "b"]
    assert tests_gen.function_names("def f(:") == []


def test_tests_valides_et_invalides():
    assert tests_gen.is_valid_tests("from solution import f\n\ndef test_a():\n    assert f(1) == 1\n")
    assert not tests_gen.is_valid_tests("pas du python")
    assert not tests_gen.is_valid_tests("from solution import f\nx = 1\n")       # pas de test_
    assert not tests_gen.is_valid_tests("def test_a():\n    assert True\n")     # pas d'import


def test_extraction_tests_avec_balises_markdown():
    out = {"tests": "```python\nfrom solution import f\n\ndef test_a():\n    assert f(1) == 1\n```"}
    src = tests_gen.extract_tests(out)
    assert src.startswith("from solution import f") and "```" not in src


def test_correctif_refuse_si_identique_ou_invalide():
    original = "def f(n):\n    return n + 1\n"
    assert tests_gen.extract_fix({"patched_code": original}, original, ["f"]) is None
    assert tests_gen.extract_fix({"patched_code": "def f(:"}, original, ["f"]) is None
    assert tests_gen.extract_fix({"patched_code": "def g(n):\n    return n\n"}, original, ["f"]) is None
    good = tests_gen.extract_fix({"patched_code": "def f(n):\n    return n\n"}, original, ["f"])
    assert good == "def f(n):\n    return n\n"


def test_erreur_de_syntaxe_est_un_message_valide():
    ev = reply_error("Erreur")
    assert set(ev) == {"speech", "display_md", "highlight_lines", "gesture", "emotion", "sources"}
