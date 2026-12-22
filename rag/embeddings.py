"""Modèles d'embeddings derrière une interface commune.

- SentenceTransformerEmbedder : modèle réel, gratuit (multilingual-e5-small).
- HashingEmbedder : embedder déterministe hors-ligne (n-grammes de caractères
  hachés). Il sert aux TESTS UNITAIRES et à vérifier le pipeline sans télécharger
  de modèle. Ses scores ne doivent JAMAIS être présentés comme ceux du vrai modèle.
"""
from __future__ import annotations

import math
import zlib
from collections import Counter
from typing import Protocol, Sequence

import numpy as np

from .text_utils import normalize


class Embedder(Protocol):
    name: str

    def encode_passages(self, texts: Sequence[str]) -> np.ndarray: ...
    def encode_queries(self, texts: Sequence[str]) -> np.ndarray: ...


class SentenceTransformerEmbedder:
    """Wrapper de sentence-transformers. Les vecteurs sont normalisés (norme 1),
    donc le produit scalaire équivaut au cosinus.

    Les modèles E5 exigent les préfixes « passage: » et « query: » ; les oublier
    dégrade nettement la qualité de recherche.
    """

    def __init__(self, model_name: str, batch_size: int = 32, device: str | None = None):
        from sentence_transformers import SentenceTransformer  # import différé : lourd
        self.name = model_name
        self._batch = batch_size
        self._is_e5 = "e5" in model_name.lower()
        self._model = SentenceTransformer(model_name, device=device)

    def _encode(self, texts: Sequence[str], prefix: str) -> np.ndarray:
        prefixed = [prefix + t for t in texts] if self._is_e5 else list(texts)
        return self._model.encode(prefixed, batch_size=self._batch, normalize_embeddings=True,
                                  convert_to_numpy=True, show_progress_bar=False).astype(np.float32)

    def encode_passages(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts, "passage: ")

    def encode_queries(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts, "query: ")


class HashingEmbedder:
    """Embedding « sac de n-grammes de caractères » haché en `dim` dimensions.

    Hachage signé : chaque n-gramme ajoute +w ou -w à une case, ce qui réduit le
    biais des collisions. Pondération sous-linéaire (1 + log tf), puis norme 1.
    """

    def __init__(self, dim: int = 512, ngram_range: tuple[int, int] = (3, 5)):
        self.name = f"hashing-{dim}"
        self._dim = dim
        self._ngrams = ngram_range

    def _encode(self, texts: Sequence[str]) -> np.ndarray:
        out = np.zeros((len(texts), self._dim), dtype=np.float32)
        lo, hi = self._ngrams
        for row, text in enumerate(texts):
            s = f" {normalize(text)} "
            grams = Counter(s[i:i + n] for n in range(lo, hi + 1) for i in range(len(s) - n + 1))
            for gram, count in grams.items():
                h = zlib.crc32(gram.encode("utf-8"))
                sign = 1.0 if (h >> 16) & 1 else -1.0
                out[row, h % self._dim] += sign * (1.0 + math.log(count))
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.maximum(norms, 1e-9)

    def encode_passages(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts)

    def encode_queries(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts)


class CachedQueryEmbedder:
    """Mémorise les embeddings de requêtes : utile quand l'évaluation rejoue les
    mêmes questions avec plusieurs configurations de recherche."""

    def __init__(self, inner: Embedder):
        self.name = inner.name
        self._inner = inner
        self._cache: dict[str, np.ndarray] = {}

    def encode_passages(self, texts: Sequence[str]) -> np.ndarray:
        return self._inner.encode_passages(texts)

    def encode_queries(self, texts: Sequence[str]) -> np.ndarray:
        missing = [t for t in dict.fromkeys(texts) if t not in self._cache]
        if missing:
            for t, v in zip(missing, self._inner.encode_queries(missing)):
                self._cache[t] = v
        return np.stack([self._cache[t] for t in texts])


def get_embedder(name: str) -> Embedder:
    """Fabrique : « hashing » -> embedder de test ; sinon modèle sentence-transformers."""
    if name.startswith("hashing"):
        return HashingEmbedder()
    return SentenceTransformerEmbedder(name)
