"""Inspecte les résultats de génération cas par cas : POURQUOI line_f1 est bas ?

Usage :
    python -m rag.evaluation.inspect_generation                       # rag/results par défaut
    python -m rag.evaluation.inspect_generation --dir rag/results_prompt_v2

Pour chaque cas et chaque condition : lignes fautives (gold), lignes BRUTES du LLM, lignes
conservées après filtrage, nombre de lignes invalides, sources citées et line_f1.
Permet de distinguer « le LLM désigne aussi le leurre » de « le LLM invente des lignes ».
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..config import settings
from .common import load_json


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=settings.results_dir)
    ap.add_argument("--file", default="generation_results.json")
    args = ap.parse_args()

    path = args.dir / args.file
    if not path.exists():
        raise SystemExit(f"Introuvable : {path} (lancez d'abord eval_generation)")
    data = json.loads(path.read_text(encoding="utf-8"))
    gold = {c["id"].split("#")[0]: c["gold_lines"] for c in load_json("generation_cases.json")}

    for cond, rows in data["cases"].items():
        print(f"\n=== {cond} ===")
        print(f"{'cas':8} {'gold':8} {'brut LLM':12} {'gardées':10} {'inval.':6} {'f1':5}  sources citées")
        decoy_both = invented = empty = 0
        for r in rows:
            g = gold.get(r["id"].split("#")[0], [])
            raw = r.get("raw_lines")
            kept = r["reply"]["highlight_lines"]
            inval = (r.get("violations") or {}).get("invalid_lines", "?")
            if raw is None:
                raw_s = "n/a"
            else:
                raw_s = str(raw)
            if not kept:
                empty += 1
            if isinstance(inval, int) and inval > 0:
                invented += 1
            if len(kept) > len(g):
                decoy_both += 1
            print(f"{r['id']:8} {str(g):8} {raw_s:12} {str(kept):10} {str(inval):6} "
                  f"{r['line_f1']:.2f}  {', '.join(r['reply']['sources']) or '-'}")
        n = len(rows)
        print(f"-> {decoy_both}/{n} cas : plus de lignes désignées que de lignes fautives (leurre inclus) ; "
              f"{invented}/{n} avec ligne hors candidates ; {empty}/{n} sans aucune ligne")


if __name__ == "__main__":
    main()
