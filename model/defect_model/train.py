"""Fine-tune CodeBERT for 7-class defect classification (use a GPU, e.g. Google Colab)."""
import argparse
import json
import random

import numpy as np
import torch
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader
from transformers import (AutoModelForSequenceClassification, AutoTokenizer,
                          get_linear_schedule_with_warmup)

from build_dataset import LABELS


def load(name):
    return [json.loads(l) for l in open(f"data/{name}.jsonl", encoding="utf-8")]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="microsoft/codebert-base")
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--out", default="models/codebert")
    args = parser.parse_args()
    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    tok = AutoTokenizer.from_pretrained(args.base)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.base, num_labels=len(LABELS),
        id2label=dict(enumerate(LABELS)), label2id={l: i for i, l in enumerate(LABELS)}).to(device)

    def collate(rows):
        batch = tok([r["code"] for r in rows], truncation=True, max_length=512,
                    padding=True, return_tensors="pt")
        batch["labels"] = torch.tensor([LABELS.index(r["label"]) for r in rows])
        return batch

    train = DataLoader(load("train"), batch_size=args.batch, shuffle=True, collate_fn=collate)
    val = DataLoader(load("val"), batch_size=args.batch, collate_fn=collate)
    counts = np.bincount([LABELS.index(r["label"]) for r in load("train")], minlength=len(LABELS))
    weights = torch.tensor(counts.sum() / (len(LABELS) * counts.clip(1)), dtype=torch.float).to(device)
    loss_fn = torch.nn.CrossEntropyLoss(weight=weights)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    steps = len(train) * args.epochs
    scheduler = get_linear_schedule_with_warmup(optimizer, int(0.1 * steps), steps)

    best, patience = 0.0, 0
    for epoch in range(args.epochs):
        model.train()
        total = 0.0
        for batch in train:
            batch = batch.to(device)
            labels = batch.pop("labels")
            loss = loss_fn(model(**batch).logits, labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            optimizer.zero_grad()
            total += loss.item()
        model.eval()
        truth, pred = [], []
        with torch.no_grad():
            for batch in val:
                batch = batch.to(device)
                truth += batch.pop("labels").tolist()
                pred += model(**batch).logits.argmax(-1).tolist()
        score = f1_score(truth, pred, average="macro")
        print(f"epoch {epoch + 1} loss {total / len(train):.3f} val macro-F1 {score:.3f}")
        if score > best:
            best, patience = score, 0
            model.save_pretrained(args.out)
            tok.save_pretrained(args.out)
        else:
            patience += 1
            if patience == 3:
                break
    print("best val macro-F1", round(best, 3))


if __name__ == "__main__":
    main()
