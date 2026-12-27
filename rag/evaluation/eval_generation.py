"""Évaluation de la GÉNÉRATION : le RAG améliore-t-il vraiment les explications ?

Usage :
    ollama serve   (dans un autre terminal) puis  ollama pull llama3.2:3b
    python -m rag.evaluation.eval_generation                       # modèle réel
    python -m rag.evaluation.eval_generation --model qwen2.5-coder:7b --repeats 3
    python -m rag.evaluation.eval_generation --prompt v2           # ancien prompt (comparaison A/B)
    python -m rag.evaluation.eval_generation --fake                # test du pipeline SANS LLM

Protocole : chaque cas (code bogué + diagnostic) est traité DEUX fois, avec le même LLM
et la même graine : sans RAG (pas de documentation) et avec RAG (extraits retrouvés).
Seule la documentation change, donc l'écart mesuré est l'effet du RAG.

Pour tester la sélection des lignes, le diagnostic contient la bonne ligne ET une ligne
« leurre » : le mentor doit désigner la bonne et ignorer le leurre.

Métriques (toutes entre 0 et 1) :
  line_f1       F1 entre lignes désignées et lignes fautives réelles
  concept       part des concepts attendus mentionnés dans l'explication
  grounded      part des mots de l'explication présents dans le code + les extraits
  format_ok     le LLM a produit tous les champs du contrat (avant nettoyage)
  speech_ok     le speech respecte « court, sans markdown ni code » (avant nettoyage)
  lines_valid   le LLM n'a désigné AUCUNE ligne hors candidates (avant filtrage)
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from ..config import settings
from ..llm import FakeLLM, OllamaClient
from ..mentor import Mentor, build_query
from ..prompts import DEFAULT_PROMPT_VERSION, PROMPT_VERSIONS
from . import plots
from .common import build_eval_retriever, load_json, save_json
from .metrics import bootstrap_ci, concept_coverage, groundedness, line_prf

CONDITIONS = ("no_rag", "rag")
METRIC_LABELS = {"line_f1": "Bonne ligne\ndésignée (F1)", "concept": "Concepts\nclés couverts",
                 "grounded": "Ancrage dans\nles sources", "format_ok": "JSON conforme\nau contrat",
                 "speech_ok": "Speech court,\nsans markdown", "lines_valid": "Aucune ligne\ninventée"}


def make_findings(case: dict) -> dict:
    """Diagnostic fourni au mentor : lignes fautives + UN leurre (première ligne non vide non fautive)."""
    gold = case["gold_lines"]
    lines = case["code"].split("\n")
    decoy = next((i for i, l in enumerate(lines, 1) if l.strip() and i not in gold), None)
    suspects = [{"line": g, "score": 0.7} for g in gold] + ([{"line": decoy, "score": 0.3}] if decoy else [])
    return {"cls": {"label": case["label"], "confidence": 0.9, "abstain": False,
                    "suspect_lines": suspects}, "static": []}


def fake_llm_reply(messages: list[dict]) -> dict:
    """LLM factice pour tester la plomberie : désigne la 1re ligne candidate et cite le 1er extrait."""
    user = messages[-1]["content"]
    cand = re.search(r"Lignes candidates: \[(\d+)", user)
    src = re.search(r"^\[([\w]+#\d+)\]", user, re.M)
    return {"speech": "Regarde la ligne indiquée.", "display_md": "Explication factice du pipeline.",
            "highlight_lines": [int(cand.group(1))] if cand else [], "gesture": "point",
            "emotion": "neutral", "sources": [src.group(1)] if src else []}


def run_case(mentor: Mentor, retriever, case: dict, condition: str) -> dict:
    findings = make_findings(case)
    docs = retriever.search(build_query(case["question"], findings, []), k=settings.top_k,
                            mode=settings.search_mode, max_per_doc=settings.max_per_doc)
    reply, meta = mentor.explain_with_meta(case["code"], findings, docs, [], case["lang"], None,
                                           case["question"], use_docs=(condition == "rag"))
    v = meta["violations"]
    text = f"{reply['speech']} {reply['display_md']}"
    evidence = case["code"] + (" " + " ".join(d["text"] for d in docs) if condition == "rag" else "")
    _, _, f1 = line_prf(reply["highlight_lines"], case["gold_lines"])
    _, _, f1_llm = line_prf((v or {}).get("llm_lines", []), case["gold_lines"])   # AVANT garde-fou
    return {"id": case["id"], "condition": condition, "error": meta["error"], "latency_s": meta["latency_s"],
            "line_f1": f1 if v else 0.0,
            "line_f1_llm": f1_llm if v else 0.0,
            "concept": concept_coverage(text, case["concepts"]) if v else 0.0,
            "grounded": groundedness(text, evidence) if v else 0.0,
            "format_ok": float(v["missing_keys"] == 0) if v else 0.0,
            "speech_ok": float(not v["speech_cleaned"]) if v else 0.0,
            "lines_valid": float(v["invalid_lines"] == 0) if v else 0.0,
            "n_sources": len(reply["sources"]), "violations": v,
            "raw_lines": (meta.get("raw") or {}).get("highlight_lines"),
            "raw_sources": (meta.get("raw") or {}).get("sources"),
            "retrieved": [d["id"] for d in docs] if condition == "rag" else [],
            "reply": reply, "human_pedagogy_score_0_10": None}


def paired_difference(rows: dict[str, list[dict]], metric: str) -> tuple[float, float, float]:
    """Moyenne et IC95 % de (avec RAG - sans RAG), cas par cas (bootstrap apparié)."""
    by_case = {c: {r["id"]: r[metric] for r in rows[c]} for c in CONDITIONS}
    diffs = [by_case["rag"][i] - by_case["no_rag"][i] for i in by_case["rag"] if i in by_case["no_rag"]]
    return bootstrap_ci(diffs)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=settings.llm_model)
    ap.add_argument("--embedder", default=settings.embed_model)
    ap.add_argument("--repeats", type=int, default=1, help="répétitions avec des graines différentes")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT_VERSION, choices=PROMPT_VERSIONS,
                    help="version du prompt système (v2 = ancien, v3 = scores de suspicion envoyés)")
    ap.add_argument("--guard", choices=("on", "off"), default="on",
                    help="garde-fou de lignes (on : garde la ligne la plus suspecte ; off : sortie du LLM seule)")
    ap.add_argument("--fake", action="store_true", help="LLM factice : teste le pipeline, pas la qualité")
    ap.add_argument("--out", type=Path, default=settings.results_dir)
    args = ap.parse_args()

    cases = load_json("generation_cases.json")
    retriever, _ = build_eval_retriever(args.embedder, max_per_doc=settings.max_per_doc)

    if args.fake:
        llm_factory = lambda seed: FakeLLM(fake_llm_reply)
        tag, note_extra = "_FAKE", " · LLM FACTICE : test du pipeline, ne pas citer"
    else:
        probe = OllamaClient(args.model)
        if not probe.health():
            raise SystemExit(f"Ollama injoignable ou modèle absent. Lancez : ollama serve  et  ollama pull {args.model}")
        llm_factory = lambda seed: OllamaClient(args.model, seed=seed)
        tag, note_extra = "", ""
    if args.embedder.startswith("hashing"):
        tag, note_extra = tag + "_HASHING", note_extra + " · embedder de test"

    rows: dict[str, list[dict]] = {c: [] for c in CONDITIONS}
    for rep in range(args.repeats):
        mentor = Mentor(llm_factory(settings.llm_seed + rep), prompt_version=args.prompt,
                         line_guard=(args.guard == "on"))
        for case in cases:
            for cond in CONDITIONS:
                r = run_case(mentor, retriever, case, cond)
                r["id"] = case["id"] if args.repeats == 1 else f"{case['id']}#r{rep}"
                rows[cond].append(r)
                print(f"[{cond:6}] {r['id']:8} line_f1={r['line_f1']:.2f} concept={r['concept']:.2f} "
                      f"{'ERREUR LLM' if r['error'] else ''}")

    metrics = list(METRIC_LABELS) + ["line_f1_llm"]   # line_f1_llm : le LLM seul, sans garde-fou
    summary = {c: {m: bootstrap_ci([r[m] for r in rows[c]]) for m in metrics} for c in CONDITIONS}
    extras = {c: {"latency_s_mean": sum(r["latency_s"] for r in rows[c]) / len(rows[c]),
                  "llm_errors": sum(1 for r in rows[c] if r["error"]),
                  "cited_at_least_one_source": (sum(1 for r in rows[c] if r["n_sources"] > 0) / len(rows[c]))
                  if c == "rag" else None} for c in CONDITIONS}
    paired = {m: paired_difference(rows, m) for m in metrics}

    model_name = "factice" if args.fake else args.model
    note = f"LLM : {model_name} · embedder : {args.embedder} · prompt {args.prompt} · garde-fou lignes {args.guard}{note_extra}"
    out = args.out
    save_json({"model": model_name, "summary": summary, "extras": extras, "paired_rag_minus_norag": paired,
               "cases": rows}, out / f"generation_results{tag}.json")

    print("\n" + note)
    print(f"{'métrique':14} {'sans RAG':>10} {'avec RAG':>10} {'écart [IC95 %]':>24}")
    for m in metrics:
        d = paired[m]
        print(f"{m:14} {summary['no_rag'][m][0]:10.2f} {summary['rag'][m][0]:10.2f} "
              f"{d[0]:+9.2f} [{d[1]:+.2f}, {d[2]:+.2f}]")
    print("line_f1 = pipeline complet (après garde-fou) ; line_f1_llm = le LLM seul, avant garde-fou.")
    print(f"Citations produites avec RAG : {extras['rag']['cited_at_least_one_source']:.0%} · "
          f"latence moyenne : {extras['no_rag']['latency_s_mean']:.1f}s sans RAG, "
          f"{extras['rag']['latency_s_mean']:.1f}s avec RAG")

    plots.plot_generation_ablation(summary, METRIC_LABELS, out / f"fig7_generation_ablation{tag}.png",
                                   len(cases) * args.repeats, note)
    print(f"Figure et résultats écrits dans {out}")


if __name__ == "__main__":
    main()
