"""Configuration du backend. Chaque réglage peut être surchargé par une variable d'environnement.

Les modules de l'équipe vivent à la racine du projet (model/, rag/). Le backend les trouve
grâce à ROOT_DIR, sans rien copier ni modifier chez eux.
"""
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
MODEL_DIR = ROOT_DIR / "model" / "defect_model"
RAG_DIR = ROOT_DIR / "rag"

# Le baseline de Chaimae donne des scores de suspicion faibles (~0,03). Le repli de Latifa
# (LINE_FALLBACK_MIN, 0,5 par défaut) ne désignerait donc jamais de ligne : l'avatar ne
# pointerait rien. On abaisse le seuil, sauf si l'utilisateur l'a défini explicitement.
# Doit être fait avant le premier import de rag.config. Les variables de Latifa
# ont toutes le préfixe RAG_ (RAG_LLM_MODEL, RAG_TOP_K, RAG_LINE_FALLBACK_MIN...).
os.environ.setdefault("RAG_LINE_FALLBACK_MIN", "0")   # rag/config.py préfixe par RAG_


def _flag(name: str) -> bool:
    return os.getenv(name, "0").strip().lower() in ("1", "true", "yes", "on")


class Settings:
    # Mode mock par module : 1 = faux module (développement), 0 = vrai module de l'équipe.
    mock_model = _flag("MOCK_MODEL")   # Chaimae : classify_defect
    mock_rag = _flag("MOCK_RAG")       # Latifa : retrieve / explain
    mock_llm = _flag("MOCK_LLM")       # LLM Ollama : génération de tests et de correctifs

    # Modèle dédié à la génération de tests et de correctifs. Vide = même modèle que
    # l'explication (LLM_MODEL, celui que Latifa a évalué : llama3.2:3b).
    tests_model = os.getenv("TESTS_LLM_MODEL", "")

    # Chaimae : "baseline.joblib" (présent dans le dépôt) ou "models/codebert" (après entraînement).
    model_path = os.getenv("MODEL_PATH", str(MODEL_DIR / "models" / "baseline.joblib"))
    # Probabilité de défaut dans cette bande => abstention (l'avatar doit hésiter, sans affirmer).
    abstain_low = float(os.getenv("ABSTAIN_LOW", "0.4"))
    abstain_high = float(os.getenv("ABSTAIN_HIGH", "0.6"))

    rag_k = int(os.getenv("RAG_K", "4"))
    sandbox_timeout_s = int(os.getenv("SANDBOX_TIMEOUT", "30"))
    session_timeout_s = float(os.getenv("SESSION_TIMEOUT", "900"))   # CPU : une session peut durer 5 min
    max_lines = int(os.getenv("MAX_LINES", "200"))
    max_chars = int(os.getenv("MAX_CHARS", "10000"))


settings = Settings()
