"""Vérifie en les EXÉCUTANT les affirmations techniques des fiches du corpus.

Pourquoi ? Une fiche fausse est pire qu'une fiche absente : le mentor la répéterait
avec assurance. Chaque contrôle ci-dessous reproduit l'exemple d'une fiche et vérifie
que le comportement décrit (le bug, puis la correction) est réel.

Usage :  python -m rag.verify_examples
Quand vous ajoutez une fiche avec un exemple, ajoutez ici le contrôle correspondant.
"""
from __future__ import annotations

import contextlib
import copy
import io
import math
import re
import subprocess
import sys
import tempfile
import textwrap
from decimal import Decimal
from pathlib import Path

CHECKS: list[tuple[str, callable]] = []


def check(fiche: str):
    """Décorateur : enregistre un contrôle rattaché à une fiche."""
    def register(fn):
        CHECKS.append((fiche, fn))
        return fn
    return register


def raises(exc, fn, *args):
    """Vrai si fn(*args) lève exactement le type d'exception attendu."""
    try:
        fn(*args)
    except exc:
        return True
    except Exception:
        return False
    return False


# ---------------------------------------------------------------- off-by-one
@check("off_by_one + off_by_one_en")
def _():
    items = [1, 2, 3]
    assert list(range(3)) == [0, 1, 2] and list(range(1, 3)) == [1, 2]
    assert raises(IndexError, lambda: [items[i] for i in range(len(items) + 1)])
    assert sum(items[i] for i in range(len(items))) == 6 == sum(x for x in items)
    assert list(enumerate("ab")) == [(0, "a"), (1, "b")]


@check("off_by_one_slices")
def _():
    l = [10, 20, 30, 40]
    assert l[1:3] == [20, 30] and l[-1] == 40 and l[:-1] == [10, 20, 30]
    assert len(l[0:2]) == 2 and len(l[0:3]) == 3 and l[:3] == l[0:3]
    assert raises(IndexError, lambda: l[len(l)]) and l[len(l) - 1] == 40
    assert l[10:20] == []                                    # une tranche hors limites ne lève rien
    assert all(len(l[a:b]) == b - a for a in range(4) for b in range(a, 5))


@check("off_by_one_while")
def _():
    def count(n, strict):
        i = runs = 0
        while (i < n) if strict else (i <= n):
            i += 1
            runs += 1
        return runs, i
    assert count(3, strict=False) == (4, 4)                  # i <= n : une itération de trop
    assert count(3, strict=True) == (3, 3)
    assert [count(n, True)[0] for n in (0, 1, 2)] == [0, 1, 2]


# ------------------------------------------------------------------ conditions
@check("wrong_condition + wrong_condition_en")
def _():
    est_admis_faux = lambda note: note > 10
    est_admis = lambda note: note >= 10
    assert est_admis_faux(10) is False and est_admis(10) is True
    assert (lambda age: age > 18)(18) is False and (lambda age: age >= 18)(18) is True


@check("wrong_condition_and_or")
def _():
    assert all((x > 0 or x < 10) for x in (-5, 3, 50))       # toujours vrai
    assert (0 < 50 < 10) is False and (0 < 3 < 10) is True
    assert all((x != 1 or x != 2) for x in (1, 2, 3))        # toujours vrai
    assert [(x != 1 and x != 2) for x in (1, 2, 3)] == [False, False, True]
    assert [(x not in (1, 2)) for x in (1, 2, 3)] == [False, False, True]
    for a in (True, False):                                  # lois de De Morgan
        for b in (True, False):
            assert (not (a and b)) == ((not a) or (not b))
            assert (not (a or b)) == ((not a) and (not b))
    assert (not True and False) is False and (not (True and False)) is True and (not True and False) != (not (True and False))


@check("wrong_condition_float")
def _():
    assert (0.1 + 0.2 == 0.3) is False and 0.1 + 0.2 == 0.30000000000000004
    assert math.isclose(0.1 + 0.2, 0.3) and abs(0.1 + 0.2 - 0.3) < 1e-9
    assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")


# ------------------------------------------------------------------------ None
@check("missing_none_check + missing_none_check_en")
def _():
    users = {1: "ali"}
    assert users.get(2) is None and raises(AttributeError, lambda: users.get(2).upper())
    assert users.get(1).upper() == "ALI"
    assert raises(AttributeError, lambda: re.search(r"\d", "abc").group(0))


@check("none_returning_functions")
def _():
    l = [3, 1, 2]
    assert l.sort() is None and l == [1, 2, 3]
    assert [1].append(2) is None and [1].reverse() is None
    m = [3, 1, 2]
    triee = m.sort()
    assert triee is None and raises(TypeError, lambda: triee[0])
    assert sorted([3, 1, 2]) == [1, 2, 3]
    assert re.search(r"\d", "abc") is None and {}.get("x") is None


# -------------------------------------------------------------------- mutables
@check("mutable_default + mutable_default_en")
def _():
    def ajouter(x, items=[]):
        items.append(x)
        return items
    assert ajouter(1) == [1] and ajouter(2) == [1, 2]        # le bug
    def ajouter_ok(x, items=None):
        if items is None:
            items = []
        items.append(x)
        return items
    assert ajouter_ok(1) == [1] and ajouter_ok(2) == [2]


@check("mutable_default_dict_set")
def _():
    def enregistrer(nom, registre={}):
        registre[nom] = True
        return registre
    enregistrer("a")
    assert enregistrer("b") == {"a": True, "b": True}        # le dict est partagé
    def enregistrer_ok(nom, registre=None):
        if registre is None:
            registre = {}
        registre[nom] = True
        return registre
    enregistrer_ok("a")
    assert enregistrer_ok("b") == {"b": True}
    class Faux:
        items = []
    class Bon:
        def __init__(self):
            self.items = []
    Faux().items.append(1)
    assert Faux().items == [1]                               # partagé entre instances
    Bon().items.append(1)
    assert Bon().items == []


@check("list_copy_vs_reference")
def _():
    a = [1, 2, 3]
    b = a
    b.append(4)
    assert a == [1, 2, 3, 4]                                 # même objet
    c = a.copy()
    c.append(5)
    assert a == [1, 2, 3, 4] and a[:] == list(a) == a.copy()
    grille = [[0] * 3] * 3
    grille[0][0] = 1
    assert grille == [[1, 0, 0]] * 3                         # trois fois la même ligne
    bonne = [[0] * 3 for _ in range(3)]
    bonne[0][0] = 1
    assert bonne == [[1, 0, 0], [0, 0, 0], [0, 0, 0]]
    nested = [[1], [2]]
    shallow, deep = nested.copy(), copy.deepcopy(nested)
    nested[0].append(9)
    assert shallow[0] == [1, 9] and deep[0] == [1]           # la copie superficielle partage les sous-listes


# --------------------------------------------------------------- return / print
@check("wrong_return + wrong_return_en + return_vs_print")
def _():
    def somme_sans_return(l):
        total = 0
        for x in l:
            total += x
    assert somme_sans_return([1, 2]) is None
    def double_print(x):
        print(x * 2)
    with contextlib.redirect_stdout(io.StringIO()):          # on masque l'affichage de la démonstration
        assert double_print(2) is None
    def double(x):
        return x * 2
    assert double(2) == 4
    def first_even_faux(nums):
        for n in nums:
            if n % 2 == 0:
                return n
            return None                                      # return dans la boucle
    assert first_even_faux([1, 2, 4]) is None                # ne regarde que le 1er élément
    def first_even(nums):
        for n in nums:
            if n % 2 == 0:
                return n
        return None
    assert first_even([1, 2, 4]) == 2


# --------------------------------------------------------------------- opérateurs
@check("wrong_operator + wrong_operator_en")
def _():
    assert 2 + 4 / 2 != (2 + 4) / 2 and (2 + 4) / 2 == 3
    notes = [2, 4, 6]
    assert sum(notes) * len(notes) != 4 and sum(notes) / len(notes) == 4


@check("integer_division_modulo")
def _():
    assert 4 / 2 == 2.0 and isinstance(4 / 2, float) and isinstance(4 // 2, int)
    assert 7 // 2 == 3 and -7 // 2 == -4 and 7 % 2 == 1
    assert all(a == (a // b) * b + a % b for a in range(-9, 10) for b in (-4, -3, 3, 4))
    assert 25 / 10 == 2.5 and (25 + 10 - 1) // 10 == 3 and (20 + 10 - 1) // 10 == 2
    assert [n % 2 == 0 for n in (2, 3)] == [True, False]


@check("assignment_vs_comparison")
def _():
    assert raises(SyntaxError, compile, "if x = 3:\n    pass\n", "<test>", "exec")
    ns = {"x": 1}
    exec("x == 5", ns)
    assert ns["x"] == 1                                      # la comparaison n'a aucun effet
    exec("x = 5", ns)
    assert ns["x"] == 5


@check("operator_precedence")
def _():
    a, b = 2, 4
    assert a + b / 2 == 4.0 and (a + b) / 2 == 3.0
    assert -2 ** 2 == -4 and (-2) ** 2 == 4


# ------------------------------------------------------------------------ erreurs
@check("keyerror_dict")
def _():
    ages = {"ali": 20}
    assert raises(KeyError, lambda: ages["sara"])
    assert ages.get("sara", 0) == 0 and ages.get("sara") is None
    compteur = {}
    for mot in "a b a".split():
        compteur[mot] = compteur.get(mot, 0) + 1
    assert compteur == {"a": 2, "b": 1}


@check("typeerror_basics")
def _():
    assert raises(TypeError, lambda: "âge : " + 5)
    assert "âge : " + str(5) == f"âge : {5}" == "âge : 5"
    assert int("3") + 1 == 4 and raises(TypeError, lambda: "3" + 1)
    assert raises(TypeError, len, 5) and len(str(5)) == 1


@check("nameerror_scope")
def _():
    assert raises(NameError, eval, "variable_inconnue_xyz")
    code = "compteur = 0\ndef inc():\n    compteur += 1\ninc()\n"
    try:
        exec(code, {})
    except UnboundLocalError:
        pass
    else:
        raise AssertionError("UnboundLocalError attendue")
    def inc(c):
        return c + 1
    assert inc(0) == 1


@check("indentation_error")
def _():
    assert raises(IndentationError, compile, "if True:\npass\n", "<t>", "exec")
    assert raises(TabError, compile, "if True:\n\tx = 1\n        y = 2\n", "<t>", "exec")
    def somme_ok(l):
        t = 0
        for x in l:
            t += x
        return t                                             # hors de la boucle
    def somme_faux(l):
        t = 0
        for x in l:
            t += x
            return t                                         # dans la boucle
    assert somme_ok([1, 2, 3]) == 6 and somme_faux([1, 2, 3]) == 1


@check("infinite_loop_while")
def _():
    i, tours = 0, 0
    while i < 5 and tours < 1000:                            # garde-fou pour la démonstration
        tours += 1                                           # i n'est jamais modifié : bug
    assert tours == 1000 and i == 0
    i = 0
    while i < 5:
        i += 1
    assert i == 5


@check("string_immutability")
def _():
    s = "salut"
    def assign():
        t = "salut"
        t[0] = "S"
    assert raises(TypeError, assign)
    s.upper()
    assert s == "salut" and s.upper() == "SALUT"
    assert "S" + s[1:] == "Salut" == s.replace("s", "S", 1)
    assert "".join(["a", "b"]) == "ab"


@check("exceptions_try_except")
def _():
    assert raises(ValueError, int, "x")
    def nu():
        try:
            raise KeyboardInterrupt
        except:                                              # noqa: E722 (c'est le contre-exemple)
            return "attrapée"
    assert nu() == "attrapée"
    def large():
        try:
            raise KeyboardInterrupt
        except Exception:
            return "attrapée"
    assert raises(KeyboardInterrupt, large)                  # except Exception ne l'attrape pas
    def lire(texte):
        try:
            return int(texte)
        except ValueError:
            return 0
    assert lire("12") == 12 and lire("x") == 0


# ------------------------------------------------------------------- pytest / outils
@check("pytest_basics + pytest_parametrize + pytest_fixtures_basics + testing_edge_cases")
def _():
    tests = textwrap.dedent('''
        import pytest

        def somme(l):
            return sum(l)

        def moyenne(notes):
            return sum(notes) / len(notes)

        def test_somme():
            assert somme([1, 2, 3]) == 6

        @pytest.mark.parametrize("entree, attendu", [([1, 2, 3], 6), ([], 0), ([5], 5)])
        def test_somme_param(entree, attendu):
            assert somme(entree) == attendu

        @pytest.fixture
        def notes():
            return [12, 15, 9]

        def test_moyenne(notes):
            assert moyenne(notes) == 12

        def test_exception():
            with pytest.raises(ZeroDivisionError):
                moyenne([])

        def test_float():
            assert 0.1 + 0.2 == pytest.approx(0.3)

        def test_tmp_path(tmp_path):
            f = tmp_path / "a.txt"
            f.write_text("x")
            assert f.read_text() == "x"

        def test_capsys(capsys):
            print("salut")
            assert capsys.readouterr().out == "salut\\n"

        def test_echec_voulu():
            assert somme([1, 2]) == 4
    ''')
    with tempfile.TemporaryDirectory() as d:
        Path(d, "test_x.py").write_text(tests, encoding="utf-8")
        run = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", d],
                             capture_output=True, text=True)
    out = run.stdout
    assert "1 failed, 9 passed" in out and run.returncode == 1   # code de sortie 1 si un test échoue
    assert "test_somme_param[entree1-0]" in out                  # nom du cas dans le rapport


@check("debugging_print_pdb + docstrings_and_comments")
def _():
    x = 3
    assert f"{x=}" == "x=3" and callable(breakpoint)
    assert raises(AssertionError, lambda: (_ for _ in ()).throw(AssertionError("m")))
    def moyenne(notes):
        """Renvoie la moyenne des notes."""
        return sum(notes) / len(notes)
    assert moyenne.__doc__ == "Renvoie la moyenne des notes."


@check("equality_vs_identity")
def _():
    a, b = [1, 2], [1, 2]
    assert a == b and a is not b
    assert raises(ZeroDivisionError, lambda: 1 / 0)
    x = None
    assert x is None


def main() -> int:
    failed = 0
    for fiche, fn in CHECKS:
        try:
            fn()
            print(f"[OK]     {fiche}")
        except Exception as e:                              # noqa: BLE001
            failed += 1
            print(f"[ECHEC]  {fiche} : {type(e).__name__}: {e}")
    print(f"\n{len(CHECKS) - failed}/{len(CHECKS)} contrôles réussis")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
