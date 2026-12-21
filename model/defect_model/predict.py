"""Inference API used by the other modules.
Usage: python predict.py file.py [--model models/codebert]"""
import argparse
import ast
import json
from pathlib import Path

import numpy as np

from build_dataset import LABELS, strip_docstrings


class Detector:
    def __init__(self, path="models/codebert"):
        path = str(path)
        if path.endswith(".joblib"):
            import joblib
            model = joblib.load(path)
            order = [list(model.classes_).index(i) for i in range(len(LABELS))]
            self.proba = lambda codes: model.predict_proba(codes)[:, order]
        else:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            device = "cuda" if torch.cuda.is_available() else "cpu"
            tok = AutoTokenizer.from_pretrained(path)
            net = AutoModelForSequenceClassification.from_pretrained(path).to(device).eval()

            def proba(codes):
                out = []
                for i in range(0, len(codes), 16):
                    batch = tok(codes[i:i + 16], truncation=True, max_length=512,
                                padding=True, return_tensors="pt").to(device)
                    with torch.no_grad():
                        out.append(net(**batch).logits.softmax(-1).cpu().numpy())
                return np.concatenate(out)

            self.proba = proba

    def rank_lines(self, code):
        """Occlusion: hide one line at a time; a large drop in P(defect) marks a suspect line."""
        lines = code.splitlines()
        candidates = [i for i, l in enumerate(lines)
                      if not l.lstrip().startswith(("def ", "class ", "import ", "from ", "@"))]
        if not candidates:
            return []
        variants = [code]
        for i in candidates:
            indent = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
            variants.append("\n".join(lines[:i] + [indent + "pass"] + lines[i + 1:]))
        defect = 1 - self.proba(variants)[:, 0]
        ranked = [(i + 1, float(defect[0] - d)) for i, d in zip(candidates, defect[1:])]
        return sorted(ranked, key=lambda x: -x[1])

    def analyze(self, source, top_k=3):
        try:
            original = strip_docstrings(ast.parse(source))
        except SyntaxError as e:
            return {"status": "syntax_error", "line": e.lineno, "message": e.msg}
        code = ast.unparse(original)
        # map normalized line numbers back to the student's own line numbers
        line_map = {}
        for new, old in zip(ast.walk(ast.parse(code)), ast.walk(original)):
            if isinstance(new, (ast.stmt, ast.excepthandler)):
                line_map.setdefault(new.lineno, old.lineno)
        p = self.proba([code])[0]
        best = 1 + int(np.argmax(p[1:]))
        source_lines = source.splitlines()
        suspects = []
        for number, score in self.rank_lines(code):
            if score > 0 and number in line_map and len(suspects) < top_k:
                real = line_map[number]
                suspects.append({"line": real, "code": source_lines[real - 1].strip(),
                                 "score": round(score, 3)})
        defective = bool(1 - p[0] >= 0.5)
        return {"status": "ok", "is_defective": defective,
                "defect_probability": round(float(1 - p[0]), 3),
                "defect_type": LABELS[best] if defective else None,
                "type_confidence": round(float(p[best] / max(1 - p[0], 1e-9)), 3) if defective else None,
                "suspicious_lines": suspects if defective else [],
                "note": "Model prediction, not a test result."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--model", default="models/codebert")
    args = parser.parse_args()
    result = Detector(args.model).analyze(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps(result, indent=2))
