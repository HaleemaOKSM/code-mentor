"""Chargement du corpus (fichiers Markdown) et découpage en chunks.

Format d'une fiche : un front-matter YAML minimal puis des sections `## Titre`.

    ---
    title: Erreur d'indice (off-by-one)
    source: Fiche maison
    url: https://docs.python.org/...
    ---
    ## Symptôme
    ...

Le découpage respecte les sections (un chunk ne mélange jamais deux sections)
puis applique une fenêtre glissante avec chevauchement aux sections trop longues.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Document:
    doc_id: str   # nom de fichier sans extension, ex. "off_by_one"
    title: str
    source: str
    url: str
    body: str


@dataclass(frozen=True)
class Chunk:
    id: str       # "<doc_id>#<n>"
    doc_id: str
    title: str
    source: str
    url: str
    text: str

    @property
    def index_text(self) -> str:
        """Texte réellement indexé : le titre aide beaucoup les petites requêtes."""
        return f"{self.title}. {self.text}"


_FRONT_MATTER = re.compile(r"^---\n(.*?)\n---\n(.*)$", re.DOTALL)


def parse_document(path: Path) -> Document:
    raw = path.read_text(encoding="utf-8")
    meta = {"title": path.stem, "source": "Fiche maison", "url": ""}
    body = raw
    m = _FRONT_MATTER.match(raw)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip()
        body = m.group(2)
    return Document(path.stem, meta["title"], meta["source"], meta["url"], body.strip())


def load_documents(corpus_dir: Path) -> list[Document]:
    """Charge toutes les fiches `.md` (récursif), triées pour un résultat déterministe."""
    docs = [parse_document(p) for p in sorted(corpus_dir.rglob("*.md"))]
    seen: set[str] = set()
    for d in docs:
        if d.doc_id in seen:
            raise ValueError(f"Deux fiches ont le même nom de fichier : {d.doc_id}")
        seen.add(d.doc_id)
    return docs


def chunk_document(doc: Document, max_words: int = 180, overlap: int = 30) -> list[Chunk]:
    """Découpe une fiche en chunks de `max_words` mots au plus.

    - Les sections (`## ...`) ne sont jamais fusionnées.
    - Une section plus longue que `max_words` est découpée en fenêtres qui se
      chevauchent de `overlap` mots, pour ne pas couper une idée en deux.
    """
    if not 0 <= overlap < max_words:
        raise ValueError("overlap doit être dans [0, max_words)")
    sections = [s.strip() for s in re.split(r"(?m)^(?=## )", doc.body) if s.strip()]
    step = max_words - overlap
    chunks: list[Chunk] = []
    for section in sections:
        words = section.split()
        start = 0
        while True:
            window = words[start:start + max_words]
            chunks.append(Chunk(f"{doc.doc_id}#{len(chunks)}", doc.doc_id, doc.title,
                                doc.source, doc.url, " ".join(window)))
            if start + max_words >= len(words):
                break
            start += step
    return chunks


def chunk_corpus(docs: list[Document], max_words: int = 180, overlap: int = 30) -> list[Chunk]:
    return [c for d in docs for c in chunk_document(d, max_words, overlap)]


def corpus_fingerprint(docs: list[Document]) -> str:
    """Empreinte du corpus : sert à détecter un index périmé après modification des fiches."""
    h = hashlib.sha256()
    for d in docs:
        h.update(d.doc_id.encode())
        h.update(d.body.encode())
    return h.hexdigest()[:16]
