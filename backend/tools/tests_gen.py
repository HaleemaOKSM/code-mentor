"""Génération et validation des tests pytest et des correctifs proposés par le LLM.

Le LLM peut répondre dans plusieurs formats (chaîne, dictionnaire, liste). Tous sont
convertis en fichier pytest. Un format non reconnu est rejeté, jamais deviné.
"""
import ast
import re

SYSTEM_TESTS = "Tu es un ingénieur QA Python. Tu réponds uniquement avec un objet JSON valide."
SYSTEM_FIX = "Tu es un ingénieur Python. Tu réponds uniquement avec un objet JSON valide."

TEST_KEYS = ("tests", "test", "code", "content")
CALL = re.compile(r"[A-Za-z_]\w*\([^()]*\)")


def messages(system: str, user: str) -> list[dict]:
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def _clean(src) -> str:
    if not isinstance(src, str):
        return ""
    lines = [l for l in src.strip().splitlines() if not l.strip().startswith("```")]
    return "\n".join(lines).strip() + "\n" if lines else ""


def function_names(code: str) -> list[str]:
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError):
        return []
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]


def signatures(code: str) -> str:
    """Signatures et docstrings des fonctions, SANS leur corps.

    Le corps peut contenir le bug : si le LLM le voit, il écrit des tests qui valident le bug.
    Sans le corps, il ne peut déduire le comportement attendu que du nom, de la docstring et
    de la question de l'élève : c'est ce qu'on veut, la spécification.
    """
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError):
        return ""
    out = []
    for n in tree.body:
        if isinstance(n, ast.FunctionDef):
            head = f"def {n.name}({ast.unparse(n.args)}):"
            doc = ast.get_docstring(n)
            out.append(head + (f'\n    """{doc}"""' if doc else "\n    ..."))
    return "\n\n".join(out)


def build_test_prompt(code: str, names: list[str], cls: dict, lang: str, question: str = "") -> str:
    return (f"TACHE: tests\nLANGUE: {lang}\nFONCTIONS: {', '.join(names)}\n"
            f"DEFAUT SUSPECTE: {cls.get('label', 'inconnu')}\n"
            f"QUESTION DE L'ELEVE: {question or 'aucune'}\n\n"
            "Écris des tests pour ce code. Règles strictes :\n"
            "- le comportement ATTENDU vient du NOM de la fonction et de la QUESTION, jamais du code ;\n"
            "  si le nom dit « somme des entiers de 0 à n », la valeur attendue est la somme mathématique ;\n"
            "- n'exécute pas le code dans ta tête : il peut contenir le bug ;\n"
            "- tu n'as PAS le corps des fonctions : déduis le comportement attendu du nom, de la docstring et de la question ;\n"
            "- utilise uniquement des entiers positifs ou nuls, jamais de négatifs ;\n"
            "- chaque cas est une entrée de la liste ;\n"
            "- réponds uniquement en JSON, sous cette forme exacte :\n"
            '  {"tests": [{"test": "<description>", "appel": "<ex: somme(5)>", "attendu": <valeur>}]}\n\n'
            f"SIGNATURES (corps masqué volontairement) :\n{signatures(code)}")


def _expected(value):
    if isinstance(value, str):
        s = value.strip()
        try:
            return int(s)
        except ValueError:
            try:
                return float(s)
            except ValueError:
                return s
    return value


def _test_from_item(item, idx: int, names: list[str]) -> str | None:
    if not isinstance(item, dict):
        return None
    expected = next((item[k] for k in ("attendu", "expected", "resultat", "result") if k in item), None)
    if expected is None:
        return None
    expr = None
    for field in ("appel", "code", "call", "expression"):
        text = item.get(field)
        if isinstance(text, str):
            for m in CALL.finditer(text):
                if m.group(0).split("(")[0] in names:
                    expr = m.group(0)
                    break
        if expr:
            break
    if expr is None:
        return None
    label = re.sub(r"[^a-zA-Z0-9]+", "_", str(item.get("test", ""))).strip("_").lower() or "cas"
    return f"def test_{idx}_{label}():\n    assert {expr} == {_expected(expected)!r}\n"


def _as_test_source(key: str, value) -> str:
    body = str(value).strip()
    if body.startswith("def "):
        return body
    name = key if key.startswith("test_") else f"test_{key}"
    lines = [l.strip() for l in body.splitlines() if l.strip()]
    return f"def {name}():\n" + "\n".join(f"    {l}" for l in lines) + "\n"


def extract_tests(out, code: str = "") -> str | None:
    if not isinstance(out, dict):
        return None
    raw = next((out[k] for k in TEST_KEYS if k in out), None)
    names = function_names(code)
    if isinstance(raw, str):
        src = _clean(raw)
    elif isinstance(raw, dict):
        src = "\n".join(_as_test_source(k, v) for k, v in raw.items() if v)
    elif isinstance(raw, list):
        parts = [_test_from_item(item, i, names) for i, item in enumerate(raw, 1)]
        src = "\n".join(p for p in parts if p)
    else:
        return None
    src = src.strip()
    if not src:
        return None
    if names and "from solution import" not in src:
        src = f"from solution import {', '.join(names)}\n\n" + src
    return src.rstrip() + "\n"


def is_valid_tests(src) -> bool:
    if not isinstance(src, str) or not src.strip():
        return False
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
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
    except (SyntaxError, ValueError):
        return None
    new_names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    return patched if set(names) <= new_names else None
