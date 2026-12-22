"""Types partagés : ce fichier EST le contrat de la Partie 2 avec le reste de l'équipe.

Un changement ici doit être validé avec Siham (backend) et l'amie avatar,
car ces champs sont envoyés tels quels par WebSocket.
"""
from __future__ import annotations

from typing import Literal, TypedDict

# Les 7 classes de défauts (identiques à contracts/labels.json de Chaimae).
LABELS: tuple[str, ...] = (
    "correct", "off_by_one", "wrong_operator", "wrong_condition",
    "missing_none_check", "mutable_default", "wrong_return",
)

# Animations que l'avatar sait jouer (à synchroniser avec ses clips Blender).
GESTURES: frozenset[str] = frozenset({"idle", "think", "explain", "point", "nod"})
EMOTIONS: frozenset[str] = frozenset({"neutral", "happy", "thinking", "concerned"})

Gesture = Literal["idle", "think", "explain", "point", "nod"]
Emotion = Literal["neutral", "happy", "thinking", "concerned"]


class RetrievedDoc(TypedDict):
    """Un extrait de documentation retrouvé par `retrieve()`."""
    id: str        # identifiant de chunk, ex. "off_by_one#0"
    doc_id: str    # identifiant de la fiche, ex. "off_by_one"
    title: str
    source: str
    url: str
    text: str
    score: float   # dense : cosinus ; bm25 : score BM25 ; hybrid : RRF normalisé dans [0, 1]


class SuspectLine(TypedDict):
    line: int
    score: float


class Classification(TypedDict, total=False):
    """Sortie de `classify_defect()` (Chaimae)."""
    label: str
    confidence: float
    probs: dict[str, float]
    abstain: bool
    suspect_lines: list[SuspectLine]


class StaticAlert(TypedDict, total=False):
    """Alerte de l'analyse statique (Siham)."""
    line: int
    code: str
    msg: str


class Findings(TypedDict, total=False):
    cls: Classification
    static: list[StaticAlert]


class MentorReply(TypedDict):
    """Réponse du mentor, consommée par l'avatar."""
    speech: str                 # lu à voix haute : court, sans markdown ni code
    display_md: str             # explication détaillée affichée à l'écran
    highlight_lines: list[int]  # lignes à pointer (toujours parmi les candidates)
    gesture: Gesture
    emotion: Emotion
    sources: list[str]          # ids de chunks réellement fournis au LLM
