"""Calcul du diff lisible entre le code original et le code corrigé."""
import difflib


def make_diff(old: str, new: str, name: str = "solution.py") -> str:
    return "".join(difflib.unified_diff(
        old.splitlines(keepends=True), new.splitlines(keepends=True),
        fromfile=name, tofile=name))
