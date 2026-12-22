"""Evaluate on the MBPP test split and on QuixBugs (real, hand-written bugs).
Usage: python evaluate.py --model models/codebert [--quixbugs QuixBugs]"""
import argparse
import json
from pathlib import Path

from sklearn.metrics import (accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix,
                             precision_recall_fscore_support, roc_auc_score)

from build_dataset import LABELS, normalize
from predict import Detector


def binary(truth, defect):
    pred = [int(d >= 0.5) for d in defect]
    p, r, f, _ = precision_recall_fscore_support(truth, pred, average="binary", zero_division=0)
    return {"accuracy": accuracy_score(truth, pred), "balanced_accuracy": balanced_accuracy_score(truth, pred), "precision": p, "recall": r,
            "f1": f, "roc_auc": roc_auc_score(truth, defect)}


def show(title, metrics):
    print(title, {k: round(float(v), 3) for k, v in metrics.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="models/codebert")
    parser.add_argument("--quixbugs", default="QuixBugs")
    args = parser.parse_args()
    detector = Detector(args.model)

    rows = [json.loads(l) for l in open("data/test.jsonl", encoding="utf-8")]
    probs = detector.proba([r["code"] for r in rows])
    truth = [LABELS.index(r["label"]) for r in rows]
    pred = probs.argmax(1)
    print(classification_report(truth, pred, labels=range(len(LABELS)),
                                target_names=LABELS, zero_division=0, digits=3))
    print("Confusion matrix (rows = truth)\n", confusion_matrix(truth, pred, labels=range(len(LABELS))))
    show("MBPP defect vs correct:", binary([int(t > 0) for t in truth], 1 - probs[:, 0]))

    buggy = [r for r in rows if r["line"]]
    ranks = [[n for n, _ in detector.rank_lines(r["code"])] for r in buggy]
    for k in (1, 3):
        hit = sum(r["line"] in rank[:k] for r, rank in zip(buggy, ranks)) / len(buggy)
        print(f"Line localisation top-{k}: {hit:.3f}")

    root = Path(args.quixbugs)
    if root.exists():
        codes, labels = [], []
        for bad in sorted((root / "python_programs").glob("*.py")):
            good = root / "correct_python_programs" / bad.name
            if good.exists() and not bad.stem.endswith("_test") and bad.stem != "node":
                codes += [normalize(bad.read_text()), normalize(good.read_text())]
                labels += [1, 0]
        show(f"QuixBugs ({len(codes) // 2} pairs):", binary(labels, 1 - detector.proba(codes)[:, 0]))
