"""Baseline: TF-IDF over code tokens + logistic regression."""
import json
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from build_dataset import LABELS

rows = [json.loads(l) for l in open("data/train.jsonl", encoding="utf-8")]
model = make_pipeline(
    TfidfVectorizer(token_pattern=r"\w+|[^\w\s]+", ngram_range=(1, 3), min_df=2, lowercase=False),
    LogisticRegression(max_iter=3000, class_weight="balanced"))
model.fit([r["code"] for r in rows], [LABELS.index(r["label"]) for r in rows])
Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/baseline.joblib")
print("saved models/baseline.joblib")
