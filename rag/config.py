"""Configuration centrale de la Partie 2 (RAG).

Tout paramètre réglable vit ici, avec une valeur par défaut et une variable
d'environnement pour la surcharger sans modifier le code, par exemple :

    RAG_LLM_MODEL=qwen2.5-coder:7b python -m rag.demo

Choix d'outils : TOUS gratuits et exécutables en local (sentence-transformers,
numpy, Ollama). Aucune clé d'API n'est nécessaire.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env(name: str, default: str) -> str:
    return os.getenv(f"RAG_{name}", default)


@dataclass(frozen=True)
class Settings:
    # ---- Chemins ---------------------------------------------------------
    root: Path = Path(__file__).resolve().parent
    corpus_dir: Path = Path(__file__).resolve().parent / "corpus"
    index_dir: Path = Path(__file__).resolve().parent / "store"
    results_dir: Path = Path(__file__).resolve().parent / "results"

    # ---- Embeddings (modèle multilingue gratuit, ~120 Mo, tourne sur CPU) --
    # "hashing" = embedder déterministe hors-ligne, réservé aux tests unitaires.
    embed_model: str = _env("EMBED_MODEL", "intfloat/multilingual-e5-small")

    # ---- Découpage du corpus ---------------------------------------------
    chunk_words: int = int(_env("CHUNK_WORDS", "180"))
    chunk_overlap: int = int(_env("CHUNK_OVERLAP", "30"))

    # ---- Recherche --------------------------------------------------------
    top_k: int = int(_env("TOP_K", "4"))
    search_mode: str = _env("SEARCH_MODE", "hybrid")   # bm25 | dense | hybrid
    rrf_k: int = int(_env("RRF_K", "60"))              # constante de Reciprocal Rank Fusion
    candidates: int = int(_env("CANDIDATES", "20"))    # taille des listes avant fusion
    max_per_doc: int = int(_env("MAX_PER_DOC", "2"))   # diversité : max de chunks par fiche

    # ---- LLM local (Ollama) ----------------------------------------------
    llm_model: str = _env("LLM_MODEL", "llama3.2:3b")
    ollama_url: str = _env("OLLAMA_URL", "http://localhost:11434")
    llm_timeout_s: int = int(_env("LLM_TIMEOUT", "180"))
    llm_temperature: float = float(_env("LLM_TEMPERATURE", "0.2"))
    llm_seed: int = int(_env("LLM_SEED", "42"))        # reproductibilité des évaluations
    llm_max_tokens: int = int(_env("LLM_MAX_TOKENS", "700"))

    # ---- Dialogue ---------------------------------------------------------
    history_turns: int = int(_env("HISTORY_TURNS", "6"))
    max_speech_chars: int = 400
    max_speech_sentences: int = 3

    # ---- Garde-fou sur les lignes désignées (voir mentor.guard_lines) ------
    line_guard: bool = _env("LINE_GUARD", "1") not in ("0", "false", "False")
    line_margin: float = float(_env("LINE_MARGIN", "0.15"))        # écart de score toléré avec la ligne n°1
    line_fallback_min: float = float(_env("LINE_FALLBACK_MIN", "0.5"))  # score mini pour désigner sans l'aide du LLM


settings = Settings()
