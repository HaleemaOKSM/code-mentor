"""Graphiques d'évaluation (matplotlib, PNG statiques pour le rapport).

Conventions de lisibilité :
- une couleur = une entité, toujours la même d'un graphique à l'autre
  (palette catégorielle validée, daltonisme compris) ;
- valeurs écrites directement sur les barres (pas de lecture « à l'œil » sur l'axe) ;
- barres d'erreur = intervalle de confiance bootstrap à 95 % ;
- chaque figure porte une note (n, embedder) pour que l'image seule soit interprétable.
"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping, Sequence

import matplotlib

matplotlib.use("Agg")  # rendu sans écran
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

INK, INK_2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"   # slots 1-3 de la palette de référence

MODE_COLOR = {"bm25": BLUE, "dense": ORANGE, "hybrid": AQUA}
MODE_LABEL = {"bm25": "BM25 (lexical)", "dense": "Dense (embeddings)", "hybrid": "Hybride (RRF)"}
COND_COLOR = {"no_rag": BLUE, "rag": ORANGE}
COND_LABEL = {"no_rag": "Sans RAG", "rag": "Avec RAG"}

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.size": 10, "text.color": INK, "axes.labelcolor": INK_2, "xtick.color": INK_2,
    "ytick.color": INK_2, "axes.edgecolor": GRID, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "legend.frameon": False, "figure.dpi": 100,
})


def _finish(fig, ax, path: Path, title: str, subtitle: str, note: str) -> None:
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=INK, pad=26)
    ax.text(0, 1.03, subtitle, transform=ax.transAxes, fontsize=9.5, color=INK_2, va="bottom")
    if note:
        fig.text(0.01, 0.01, note, fontsize=8, color=INK_2, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _grouped_bars(ax, groups: Sequence[str], series: Mapping[str, Sequence[tuple[float, float, float]]],
                  colors: Mapping[str, str], labels: Mapping[str, str], ymax: float = 1.0,
                  fmt: str = "{:.2f}") -> None:
    """Barres groupées avec IC95 % et valeur au-dessus. series[nom] = [(moy, bas, haut), ...]."""
    n = len(series)
    width = 0.8 / n
    x = np.arange(len(groups))
    for j, (name, vals) in enumerate(series.items()):
        means = np.array([v[0] for v in vals])
        err = np.array([[v[0] - v[1] for v in vals], [v[2] - v[0] for v in vals]])
        pos = x + (j - (n - 1) / 2) * width
        ax.bar(pos, means, width * 0.92, color=colors[name], label=labels[name], zorder=3)
        ax.errorbar(pos, means, yerr=err, fmt="none", ecolor=INK_2, elinewidth=1, capsize=2.5, zorder=4)
        for px, (m, _, hi) in zip(pos, vals):
            ax.text(px, hi + 0.012 * ymax, fmt.format(m), ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(x, groups)
    ax.set_ylim(0, ymax * 1.12)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=n)
    ax.grid(axis="x", visible=False)


# ---------------------------------------------------------------------------
# Recherche
# ---------------------------------------------------------------------------
def plot_retrieval_ablation(summary: Mapping[str, Mapping[str, tuple]], metrics: Sequence[str],
                            path: Path, n: int, note: str = "") -> None:
    fig, ax = plt.subplots(figsize=(9.5, 5.4))
    series = {m: [summary[m][k] for k in metrics] for m in summary}
    pretty = {"hit@1": "Hit@1", "hit@3": "Hit@3", "hit@5": "Hit@5", "mrr": "MRR", "ndcg@5": "nDCG@5",
              "recall@5": "Rappel@5"}
    _grouped_bars(ax, [pretty.get(k, k) for k in metrics], series, MODE_COLOR, MODE_LABEL)
    ax.set_ylabel("Score (0 à 1, plus haut = mieux)")
    _finish(fig, ax, path, "Qualité de la recherche : BM25 vs dense vs hybride",
            f"Jeu de test, {n} questions · barres d'erreur = intervalle de confiance bootstrap 95 %", note)


def plot_by_language(per_lang: Mapping[str, Mapping[str, tuple]], counts: Mapping[str, int],
                     path: Path, note: str = "") -> None:
    langs = [l for l in ("fr", "en", "ar") if l in per_lang]
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    modes = list(next(iter(per_lang.values())).keys())
    series = {m: [per_lang[l][m] for l in langs] for m in modes}
    names = {"fr": "Français", "en": "Anglais", "ar": "Arabe"}
    _grouped_bars(ax, [f"{names[l]} (n={counts[l]})" for l in langs], series, MODE_COLOR, MODE_LABEL)
    ax.set_ylabel("MRR (plus haut = mieux)")
    _finish(fig, ax, path, "Robustesse multilingue : MRR par langue de la question",
            "Le corpus est en français : l'arabe et l'anglais testent les embeddings multilingues", note)


def plot_rank_distribution(rank_counts: Mapping[str, Mapping[str, int]], path: Path, note: str = "") -> None:
    cats = ["1", "2", "3", "4", "5", "absent"]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    modes = list(rank_counts)
    width = 0.8 / len(modes)
    x = np.arange(len(cats))
    for j, m in enumerate(modes):
        total = max(sum(rank_counts[m].values()), 1)
        vals = np.array([rank_counts[m].get(c, 0) / total * 100 for c in cats])
        pos = x + (j - (len(modes) - 1) / 2) * width
        ax.bar(pos, vals, width * 0.92, color=MODE_COLOR[m], label=MODE_LABEL[m], zorder=3)
        for px, v in zip(pos, vals):
            if v > 0:
                ax.text(px, v + 0.8, f"{v:.0f}", ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(x, ["Rang 1", "Rang 2", "Rang 3", "Rang 4", "Rang 5", "Absent du top 5"])
    ax.set_ylabel("% des questions")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=len(modes))
    ax.grid(axis="x", visible=False)
    _finish(fig, ax, path, "À quel rang apparaît la bonne fiche ?",
            "Une bonne recherche concentre les barres à gauche (rang 1)", note)


def plot_confusion(matrix: np.ndarray, rows: Sequence[str], cols: Sequence[str], path: Path,
                   note: str = "") -> None:
    """Matrice « fiche attendue » (lignes) vs « fiche classée 1re » (colonnes), normalisée par ligne."""
    norm = matrix / np.maximum(matrix.sum(axis=1, keepdims=True), 1)
    cmap = LinearSegmentedColormap.from_list("blue_seq", ["#eef5fd", "#257de0", "#0d3f78"])
    fig, ax = plt.subplots(figsize=(9, 6.4))
    im = ax.imshow(norm, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(cols)), cols, rotation=40, ha="right")
    ax.set_yticks(range(len(rows)), rows)
    ax.grid(False)
    for i in range(len(rows)):
        for j in range(len(cols)):
            if matrix[i, j]:
                ax.text(j, i, int(matrix[i, j]), ha="center", va="center", fontsize=9,
                        color="white" if norm[i, j] > 0.5 else INK)
    ax.set_xlabel("Fiche classée première par le système")
    ax.set_ylabel("Fiche attendue")
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, label="Part de la ligne")
    _finish(fig, ax, path, "Où se trompe la recherche ? (matrice de confusion, hybride)",
            "Diagonale = bonne fiche en première position ; les cases hors diagonale sont les confusions", note)


def plot_latency(latency: Mapping[str, Mapping[str, float]], path: Path, note: str = "") -> None:
    modes = list(latency)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    x = np.arange(len(modes))
    for j, (key, color, label) in enumerate((("p50", BLUE, "Médiane (p50)"), ("p95", ORANGE, "p95"))):
        vals = [latency[m][key] for m in modes]
        pos = x + (j - 0.5) * 0.38
        ax.bar(pos, vals, 0.36, color=color, label=label, zorder=3)
        for px, v in zip(pos, vals):
            ax.text(px, v * 1.02, f"{v:.1f}", ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(x, [MODE_LABEL[m] for m in modes])
    ax.set_ylabel("Latence par requête (ms)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    ax.grid(axis="x", visible=False)
    _finish(fig, ax, path, "Coût de la recherche : latence par requête",
            "Inclut l'encodage de la requête ; la fusion RRF ajoute un coût négligeable", note)


def plot_scope_separation(in_scores: Sequence[float], out_scores: Sequence[float], auc: float,
                          threshold: float, path: Path, note: str = "") -> None:
    fig, ax = plt.subplots(figsize=(8.5, 5))
    lo = min(list(in_scores) + list(out_scores)) - 0.02
    hi = max(list(in_scores) + list(out_scores)) + 0.02
    bins = np.linspace(lo, hi, 18)
    ax.hist(in_scores, bins=bins, color=BLUE, alpha=0.85, label=f"Questions Python (n={len(in_scores)})", zorder=3)
    ax.hist(out_scores, bins=bins, color=ORANGE, alpha=0.85, label=f"Hors sujet (n={len(out_scores)})", zorder=3)
    ax.axvline(threshold, color=INK, linestyle="--", linewidth=1.2, zorder=4)
    ymax = ax.get_ylim()[1]
    ax.text(threshold, ymax * 0.97, f" seuil conseillé = {threshold:.3f}", fontsize=9, color=INK, va="top")
    ax.set_xlabel("Meilleur cosinus requête-extrait")
    ax.set_ylabel("Nombre de questions")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2)
    ax.grid(axis="x", visible=False)
    _finish(fig, ax, path, f"Peut-on détecter une question hors sujet ? (AUC = {auc:.2f})",
            "AUC 1,0 = séparation parfaite ; 0,5 = le score ne distingue rien. Sert à régler le seuil d'abstention", note)


# ---------------------------------------------------------------------------
# Génération
# ---------------------------------------------------------------------------
def plot_generation_ablation(summary: Mapping[str, Mapping[str, tuple]], metrics: Mapping[str, str],
                             path: Path, n: int, note: str = "") -> None:
    fig, ax = plt.subplots(figsize=(10.5, 5.6))
    keys = list(metrics)
    series = {c: [summary[c][k] for k in keys] for c in summary}
    _grouped_bars(ax, [metrics[k] for k in keys], series, COND_COLOR, COND_LABEL)
    ax.tick_params(axis="x", labelsize=8.5)
    ax.set_ylabel("Score (0 à 1, plus haut = mieux)")
    _finish(fig, ax, path, "Apport du RAG sur la qualité des explications",
            f"{n} cas de code bogué · barres d'erreur = intervalle de confiance bootstrap 95 %", note)
