"""Génération et validation des tests pytest et des correctifs proposés par le LLM.

Règle : rien n'est utilisé sans validation. Un test doit parser, contenir une fonction test_
et importer depuis `solution`. Un correctif doit parser et garder les fonctions d'origine.
"""
import ast

SYSTEM_TESTS = "Tu es un ingénieur QA Python. Tu réponds uniquement avec un objet JSON valide."
SYSTEM_FIX = "Tu es un ingénieur Python. Tu réponds uniquement avec un objet JSON valide."


def messages(system: str, user: str) -> list[dict]:
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def _clean(src: str) -> str:
    lines = [l for l in src.strip().splitlines() if not l.strip().startswith("```")]
    return "\n".join(lines).strip() + "\n" if lines else ""


def function_names(code: str) -> list[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]


def build_test_prompt(code: str, names: list[str], cls: dict, lang: str) -> str:
    return (f"TACHE: tests\nLANGUE: {lang}\nFONCTIONS: {', '.join(names)}\n"
            f"DEFAUT SUSPECTE: {cls.get('label', 'inconnu')}\n\n"
            "Écris un fichier pytest pour ce code. Règles :\n"
            "- importe les fonctions avec `from solution import ...` ;\n"
            "- vérifie des valeurs de retour PRÉCISES, déduites du nom et de la docstring ;\n"
            "- n'invente aucun comportement ambigu ; chaque test est indépendant ;\n"
            "- réponds uniquement en JSON : {\"tests\": \"<code pytest>\"}.\n\n"
            f"CODE:\n{code}")


def extract_tests(out) -> str | None:
    if not isinstance(out, dict) or not isinstance(out.get("tests"), str):
        return None
    return _clean(out["tests"]) or None


def is_valid_tests(src: str) -> bool:
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return False
    has_test = any(isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
                   for n in ast.walk(tree))
    return has_test and "from solution import" in src


def build_fix_prompt(code: str, names: list[str], cls: dict, before: dict, tests: str, lang: str) -> str:
    log = (before.get("log") or "")[-1500:]
    return (f"TACHE: correction\nLANGUE: {lang}\nFONCTIONS: {', '.join(names)}\n"
            f"DEFAUT SUSPECTE: {cls.get('label', 'inconnu')}\n\n"
            f"TESTS:\n{tests}\n\nRAPPORT D'EXECUTION (échecs réels) :\n{log}\n\n"
            "Corrige le code pour que les tests passent. Change le minimum. Garde les mêmes noms de fonctions.\n"
            "Réponds uniquement en JSON : {\"patched_code\": \"<code Python complet corrigé>\"}.\n\n"
            f"CODE:\n{code}")


def extract_fix(out, original: str, names: list[str]) -> str | None:
    if not isinstance(out, dict) or not isinstance(out.get("patched_code"), str):
        return None
    patched = _clean(out["patched_code"])
    if not patched.strip() or patched.strip() == original.strip():
        return None
    try:
        tree = ast.parse(patched)
    except SyntaxError:
        return None
    new_names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    return patched if set(names) <= new_names else None
