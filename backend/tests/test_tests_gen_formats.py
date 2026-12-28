"""Le LLM répond dans plusieurs formats. Chacun doit donner un fichier pytest valide, ou rien."""
import pytest

from tools.tests_gen import extract_tests, is_valid_tests

CODE = "def somme(n):\n    return sum(range(n))\n"

CASES = {
    "liste": {"tests": [{"test": "somme jusqu'à 5", "appel": "somme(5)", "attendu": 15},
                        {"test": "somme jusqu'à 0", "code": "print(somme(0))", "attendu": 0}]},
    "chaine": {"tests": "from solution import somme\n\ndef test_cinq():\n    assert somme(5) == 15\n"},
    "dictionnaire": {"tests": {"test_cinq": "assert somme(5) == 15"}},
}


@pytest.mark.parametrize("name", list(CASES))
def test_chaque_format_donne_un_fichier_valide(name):
    src = extract_tests(CASES[name], CODE)
    assert src is not None and is_valid_tests(src)


def test_liste_produit_de_vraies_assertions():
    src = extract_tests(CASES["liste"], CODE)
    assert "assert somme(5) == 15" in src
    assert "assert somme(0) == 0" in src
    assert "from solution import somme" in src


def test_appel_hors_fonction_du_code_est_ignore():
    out = {"tests": [{"test": "x", "appel": "inconnue(3)", "attendu": 1}]}
    assert extract_tests(out, CODE) is None


def test_rien_d_exploitable_renvoie_none():
    assert extract_tests({"tests": []}, CODE) is None
    assert extract_tests({"autre": 1}, CODE) is None
    assert extract_tests(None, CODE) is None


def test_is_valid_tests_accepte_none_sans_planter():
    assert is_valid_tests(None) is False
    assert is_valid_tests("") is False
