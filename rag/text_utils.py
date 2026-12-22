"""Normalisation et tokenisation multilingues (français / anglais / arabe).

Ces fonctions servent à BM25 (recherche lexicale) et aux évaluations. Elles sont
volontairement simples, déterministes et sans dépendance externe.
"""
from __future__ import annotations

import re
import unicodedata

# Diacritiques arabes (tashkeel) et tatweel : sans valeur lexicale pour la recherche.
_ARABIC_MARKS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
_ARABIC_LETTER = re.compile(r"[\u0600-\u06FF]")


def normalize(text: str) -> str:
    """Minuscules, sans accents latins ni diacritiques arabes.

    NFKD décompose "é" en "e" + accent ; on retire ensuite les marques
    combinantes (catégorie Unicode "Mn"). Cela normalise aussi les variantes
    de l'alef arabe (أ إ آ -> ا).
    """
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return _ARABIC_MARKS.sub("", text)


# Mots vides minimaux. On GARDE volontairement is, not, in, if, for, none, and, or :
# ce sont des mots-clés Python porteurs de sens pour ce corpus.
_RAW_STOPWORDS = """
le la les un une des de du d l et en au aux ce ces cet cette mon ma mes ton ta tes
son sa ses que qui quoi dont pour par sur sous dans avec sans est sont etre suis
il elle on nous vous ils elles je tu me te se y ai as avons ont pourquoi comment
quand quel quelle quels quelles
the an of to my your its this that these those do does did how why what when where
which with without from by on at be are was were i you we they me
في من على إلى عن ما لماذا كيف هل هذا هذه ذلك التي الذي مع
"""
STOPWORDS: frozenset[str] = frozenset(normalize(w) for w in _RAW_STOPWORDS.split())


def light_stem(token: str) -> str:
    """Stemming minimal : pluriels français/anglais et article arabe « ال ».

    Un vrai stemmer (Snowball) serait plus précis mais ajoute une dépendance ;
    ce niveau suffit pour fusionner « boucle/boucles » ou « test/tests ».
    """
    if len(token) > 4 and token.endswith(("s", "x")) and not token.endswith("ss"):
        return token[:-1]
    if len(token) > 4 and token.startswith("ال"):
        return token[2:]
    return token


def tokenize(text: str) -> list[str]:
    """Texte -> liste de tokens normalisés, sans mots vides, légèrement racinisés."""
    out = []
    for tok in _TOKEN.findall(normalize(text)):
        if tok in STOPWORDS:
            continue
        if len(tok) == 1 and not tok.isdigit():
            continue
        out.append(light_stem(tok))
    return out


_FR_MARKERS = frozenset("le la les des est pourquoi comment mon ma une un dans pour que ne pas au du ai avec".split())
_EN_MARKERS = frozenset("the is why how my what does with of to in and this not are when".split())


def detect_language(text: str) -> str:
    """Détection heuristique : 'ar', 'fr' ou 'en' (suffisant pour le routage et les stats)."""
    letters = [c for c in text if c.isalpha()]
    if letters and len(_ARABIC_LETTER.findall(text)) / len(letters) > 0.3:
        return "ar"
    words = set(re.findall(r"[^\W_]+", text.lower()))
    fr, en = len(words & _FR_MARKERS), len(words & _EN_MARKERS)
    return "fr" if fr > en else "en"
