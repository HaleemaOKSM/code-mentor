"""Build a labelled Python defect dataset by injecting one bug into correct MBPP functions.
A mutant is kept only if the original tests pass before the change and fail after it.
Run in a disposable environment: it executes dataset code."""
import ast
import copy
import json
import random
import subprocess
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

warnings.filterwarnings("ignore", category=SyntaxWarning)
SEED = 42
LABELS = ["correct", "off_by_one", "wrong_comparison", "wrong_operator",
          "wrong_logic", "wrong_variable"]
CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
       ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv,
       ast.FloorDiv: ast.Mult, ast.Div: ast.Mult, ast.Mod: ast.FloorDiv}


def strip_docstrings(tree):
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and len(body) > 1 and isinstance(body[0], ast.Expr) \
                and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
            node.body = body[1:]
    return tree


def normalize(code):
    """Same formatting for every sample, so the model cannot learn style clues."""
    return ast.unparse(strip_docstrings(ast.parse(code)))


def local_names(tree):
    names = {n.arg for n in ast.walk(tree) if isinstance(n, ast.arg)}
    names |= {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    return sorted(names)


def is_site(node, label, names):
    if label == "off_by_one":
        return isinstance(node, ast.Constant) and type(node.value) is int
    if label == "wrong_comparison":
        return isinstance(node, ast.Compare) and type(node.ops[0]) in CMP
    if label == "wrong_operator":
        return isinstance(node, (ast.BinOp, ast.AugAssign)) and type(node.op) in BIN
    if label == "wrong_logic":
        return isinstance(node, ast.BoolOp) or isinstance(node, (ast.If, ast.While))
    if label == "wrong_variable":
        return isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) \
            and node.id in names and len(names) > 1
    return False


def apply(node, label, names, rng):
    if label == "off_by_one":
        node.value += rng.choice([-1, 1])
    elif label == "wrong_comparison":
        node.ops[0] = CMP[type(node.ops[0])]()
    elif label == "wrong_operator":
        node.op = BIN[type(node.op)]()
    elif label == "wrong_logic":
        if isinstance(node, ast.BoolOp):
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        else:
            node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
    elif label == "wrong_variable":
        node.id = rng.choice([n for n in names if n != node.id])


def mutate(code, label, rng):
    tree = ast.parse(code)
    names = local_names(tree)
    count = sum(is_site(n, label, names) for n in ast.walk(tree))
    for index in rng.sample(range(count), min(count, 3)):
        new = copy.deepcopy(tree)
        sites = [n for n in ast.walk(new) if is_site(n, label, names)]
        target = sites[index]
        apply(target, label, names, rng)
        yield ast.unparse(new)


def passes(code, row):
    program = "\n".join([row.get("test_setup_code", ""), code, *row["test_list"]])
    try:
        return subprocess.run([sys.executable, "-I", "-c", program],
                              capture_output=True, timeout=5).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def first_diff(a, b):
    for number, (x, y) in enumerate(zip(a.splitlines(), b.splitlines()), 1):
        if x != y:
            return number
    return 0


def process(row):
    rng = random.Random(SEED + row["task_id"])
    try:
        clean = normalize(row["code"])
    except SyntaxError:
        return []
    if not passes(clean, row):
        return []
    base = {"task_id": row["task_id"]}
    samples = [{**base, "code": clean, "label": "correct", "line": 0}]
    for label in LABELS[1:]:
        for mutant in mutate(clean, label, rng):
            if mutant != clean and not passes(mutant, row):
                samples.append({**base, "code": mutant, "label": label,
                                "line": first_diff(clean, mutant)})
                break
    return samples


def save(path, samples):
    path.write_text("".join(json.dumps(s) + "\n" for s in samples), encoding="utf-8")


if __name__ == "__main__":
    out = Path("data")
    rows = [json.loads(l) for l in open(out / "mbpp.jsonl", encoding="utf-8")]
    with ThreadPoolExecutor(8) as pool:
        groups = [g for g in pool.map(process, rows) if g]
    random.Random(SEED).shuffle(groups)  # split by function: no leakage
    n = len(groups)
    cuts = {"train": groups[:int(.8 * n)], "val": groups[int(.8 * n):int(.9 * n)],
            "test": groups[int(.9 * n):]}
    for name, part in cuts.items():
        samples = [s for g in part for s in g]
        save(out / f"{name}.jsonl", samples)
        counts = {l: sum(s["label"] == l for s in samples) for l in LABELS}
        print(name, len(part), "functions", len(samples), "samples", counts)
