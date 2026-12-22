"""Évaluation de la RECHERCHE (aucun LLM requis).

Usage :
    python -m rag.evaluation.eval_retrieval                      # modèle réel (E5)
    python -m rag.evaluation.eval_retrieval --embedder hashing   # test du pipeline hors-ligne

Protocole (conçu pour être défendable dans un rapport) :
  1. Les questions sont réparties en `dev` (réglage), `test` (score final) et `oos`
     (hors sujet). Les hyper-paramètres de fusion sont choisis sur `dev` UNIQUEMENT ;
     les scores publiés sont ceux de `test`, jamais vus pendant le réglage.
  2. Trois systèmes sont comparés : BM25, dense, hybride (ablation).
  3. Chaque score est donné avec son intervalle de confiance bootstrap à 95 %.
  4. On analyse aussi : langue, rang de la bonne fiche, confusions, erreurs, latence,
     et la capacité à détecter les questions hors sujet.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from ..config import settings
from ..embeddings import CachedQueryEmbedder
from ..retriever import MODES, Retriever
from . import plots
from .common import build_eval_retriever, load_json, save_json
from .metrics import (auc_roc, best_threshold, bootstrap_ci, first_relevant_rank, hit_at_k, ndcg_at_k,
                      percentile, recall_at_k, reciprocal_rank, to_doc_ranking)

K = 5  # profondeur d'évaluation (niveau fiche)
METRIC_FUNCS = {
    "hit@1": lambda r, rel: hit_at_k(r, rel, 1),
    "hit@3": lambda r, rel: hit_at_k(r, rel, 3),
    "hit@5": lambda r, rel: hit_at_k(r, rel, 5),
    "mrr": lambda r, rel: reciprocal_rank(r, rel, K),
    "ndcg@5": lambda r, rel: ndcg_at_k(r, rel, K),
    "recall@5": lambda r, rel: recall_at_k(r, rel, K),
}
PLOT_METRICS = ["hit@1", "hit@3", "hit@5", "mrr", "ndcg@5"]
GRID = {"rrf_k": [10, 30, 60, 100], "candidates": [10, 20, 40]}


def run_mode(retriever: Retriever, questions: list[dict], mode: str) -> list[dict]:
    """Exécute toutes les questions avec un mode de recherche et mesure chaque requête."""
    records = []
    for q in questions:
        t0 = time.perf_counter()
        res = retriever.search(q["q"], k=10, mode=mode)
        latency_ms = (time.perf_counter() - t0) * 1000
        ranked = to_doc_ranking(r["id"] for r in res)
        rel = set(q["expected"])
        records.append({
            "id": q["id"], "q": q["q"], "lang": q["lang"], "split": q["split"],
            "expected": q["expected"], "ranked": ranked[:K], "latency_ms": latency_ms,
            "rank": first_relevant_rank(ranked, rel, K),
            **{name: fn(ranked, rel) for name, fn in METRIC_FUNCS.items()},
        })
    return records


def summarize(records: list[dict]) -> dict[str, tuple[float, float, float]]:
    """Moyenne et IC95 % de chaque métrique."""
    return {name: bootstrap_ci([r[name] for r in records]) for name in METRIC_FUNCS}


def tune_on_dev(index, embedder, dev: list[dict]) -> tuple[dict, list[dict]]:
    """Choisit (rrf_k, candidates) maximisant le MRR hybride sur `dev`.

    En cas d'égalité on garde la valeur la plus proche des défauts (moins de réglage = moins de sur-ajustement).
    """
    cached = CachedQueryEmbedder(embedder)  # les requêtes dev sont ré-encodées 12 fois sinon
    rows = []
    for rrf_k, cand in itertools.product(GRID["rrf_k"], GRID["candidates"]):
        r = Retriever(index, cached, rrf_k=rrf_k, candidates=cand, max_per_doc=10)
        mrr = float(np.mean([x["mrr"] for x in run_mode(r, dev, "hybrid")]))
        rows.append({"rrf_k": rrf_k, "candidates": cand, "dev_mrr": mrr})
    best = max(rows, key=lambda x: (round(x["dev_mrr"], 6), -abs(x["rrf_k"] - settings.rrf_k),
                                    -abs(x["candidates"] - settings.candidates)))
    return {"rrf_k": best["rrf_k"], "candidates": best["candidates"]}, rows


def markdown_table(summary: dict[str, dict[str, tuple]], metrics: list[str]) -> str:
    head = "| Système | " + " | ".join(metrics) + " |\n|---|" + "---|" * len(metrics)
    lines = [head]
    for mode, s in summary.items():
        cells = [f"{s[m][0]:.2f} [{s[m][1]:.2f}–{s[m][2]:.2f}]" for m in metrics]
        lines.append(f"| {plots.MODE_LABEL[mode]} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--embedder", default=settings.embed_model)
    ap.add_argument("--out", type=Path, default=settings.results_dir)
    ap.add_argument("--no-plots", action="store_true")
    args = ap.parse_args()

    questions = load_json("retrieval_questions.json")
    dev = [q for q in questions if q["split"] == "dev"]
    test = [q for q in questions if q["split"] == "test"]
    in_scope = dev + test
    oos = [q for q in questions if q["split"] == "oos"]

    retriever, docs = build_eval_retriever(args.embedder)
    index, embedder = retriever.index, retriever.embedder
    tag = "" if not args.embedder.startswith("hashing") else "_HASHING"
    note = (f"Embedder : {embedder.name} · {len(docs)} fiches, {len(index.chunks)} chunks"
            + (" · EMBEDDER DE TEST : ne pas citer ces chiffres" if tag else ""))

    # ---- 1. Réglage sur dev ------------------------------------------------
    best, tuning_rows = tune_on_dev(index, embedder, dev)
    print(f"Réglage sur dev (n={len(dev)}) -> {best}")
    final = Retriever(index, embedder, max_per_doc=10, **best)

    # ---- 2. Ablation sur tous les systèmes -----------------------------------
    records = {m: run_mode(final, in_scope, m) for m in MODES}
    by_split = lambda recs, split: [r for r in recs if r["split"] == split]
    summary_test = {m: summarize(by_split(records[m], "test")) for m in MODES}
    summary_dev = {m: summarize(by_split(records[m], "dev")) for m in MODES}
    summary_all = {m: summarize(records[m]) for m in MODES}

    # ---- 3. Par langue (toutes les questions : n trop faible par langue sur test seul) ----
    langs = sorted({q["lang"] for q in in_scope})
    per_lang = {l: {m: bootstrap_ci([r["mrr"] for r in records[m] if r["lang"] == l]) for m in MODES} for l in langs}
    lang_counts = Counter(q["lang"] for q in in_scope)

    # ---- 4. Distribution des rangs --------------------------------------------
    rank_counts = {m: Counter(str(r["rank"]) if r["rank"] else "absent" for r in records[m]) for m in MODES}

    # ---- 5. Confusion (hybride) : fiche attendue vs fiche classée première -------
    rows_lbl = sorted({q["expected"][0] for q in in_scope})
    cols_lbl = rows_lbl + ["autre fiche"]
    conf = np.zeros((len(rows_lbl), len(cols_lbl)), dtype=int)
    for r in records["hybrid"]:
        top1 = r["ranked"][0] if r["ranked"] else None
        row = rows_lbl.index(r["expected"][0])
        if top1 in r["expected"]:
            col = row                                   # bonne fiche (même si plusieurs acceptées)
        elif top1 in rows_lbl:
            col = rows_lbl.index(top1)
        else:
            col = len(cols_lbl) - 1
        conf[row, col] += 1

    # ---- 6. Latence -------------------------------------------------------------
    latency = {m: {"p50": percentile([r["latency_ms"] for r in records[m]], 50),
                   "p95": percentile([r["latency_ms"] for r in records[m]], 95)} for m in MODES}

    # ---- 7. Détection du hors sujet (cosinus du meilleur extrait) ----------------
    in_scores = [final.top_dense_score(q["q"]) for q in in_scope]
    out_scores = [final.top_dense_score(q["q"]) for q in oos]
    auc = auc_roc(in_scores, out_scores)
    thr, youden = best_threshold(in_scores, out_scores)

    # ---- 8. Analyse d'erreurs (hybride, jeu de test) ---------------------------------
    errors = [{"id": r["id"], "q": r["q"], "expected": r["expected"], "got_top3": r["ranked"][:3],
               "rank": r["rank"]} for r in by_split(records["hybrid"], "test") if r["rank"] != 1]

    # ---- Sorties ---------------------------------------------------------------------
    out = args.out
    results = {"embedder": embedder.name, "n_chunks": len(index.chunks), "tuned": best,
               "tuning_grid": tuning_rows, "summary_test": summary_test, "summary_dev": summary_dev,
               "summary_all": summary_all, "per_language_mrr": per_lang,
               "language_counts": dict(lang_counts), "rank_counts": {m: dict(c) for m, c in rank_counts.items()},
               "latency_ms": latency,
               "scope_detection": {"auc": auc, "threshold": thr, "youden_j": youden,
                                   "in_scope_mean": float(np.mean(in_scores)),
                                   "out_scope_mean": float(np.mean(out_scores))},
               "errors_hybrid_test": errors}
    save_json(results, out / f"retrieval_results{tag}.json")
    with open(out / f"retrieval_per_question{tag}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mode", "id", "lang", "split", "expected", "top5", "rank", "hit@1", "mrr", "latency_ms"])
        for m in MODES:
            for r in records[m]:
                w.writerow([m, r["id"], r["lang"], r["split"], "|".join(r["expected"]), "|".join(r["ranked"]),
                            r["rank"] or "", r["hit@1"], round(r["mrr"], 4), round(r["latency_ms"], 2)])

    table = markdown_table(summary_test, ["hit@1", "hit@3", "hit@5", "mrr", "ndcg@5", "recall@5"])
    (out / f"retrieval_summary{tag}.md").write_text(
        f"# Évaluation de la recherche\n\n{note}\n\nRéglage (dev) : {best}\n\n"
        f"## Jeu de test (n={len(test)}), moyenne [IC95 %]\n\n{table}\n\n"
        f"## Détection hors sujet\nAUC = {auc:.3f}, seuil conseillé = {thr:.3f} (J de Youden = {youden:.2f})\n",
        encoding="utf-8")

    print(f"\nJeu de test (n={len(test)}), moyenne [IC95 %] :\n{table}")
    print(f"\nHors sujet : AUC = {auc:.3f}, seuil conseillé = {thr:.3f}")
    print(f"Questions test non classées 1res : {len(errors)}")

    if not args.no_plots:
        plots.plot_retrieval_ablation(summary_test, PLOT_METRICS, out / f"fig1_retrieval_ablation{tag}.png", len(test), note)
        plots.plot_by_language(per_lang, lang_counts, out / f"fig2_retrieval_by_language{tag}.png", note)
        plots.plot_rank_distribution(rank_counts, out / f"fig3_rank_distribution{tag}.png", note)
        plots.plot_confusion(conf, rows_lbl, cols_lbl, out / f"fig4_confusion{tag}.png", note)
        plots.plot_latency(latency, out / f"fig5_latency{tag}.png", note)
        plots.plot_scope_separation(in_scores, out_scores, auc, thr, out / f"fig6_scope_detection{tag}.png", note)
        print(f"Graphiques et tableaux écrits dans {out}")


if __name__ == "__main__":
    main()
