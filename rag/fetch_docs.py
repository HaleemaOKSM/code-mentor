"""Télécharge des pages de documentation officielle et les convertit en fiches .md.

Usage :  python -m rag.fetch_docs
À lancer sur VOTRE machine (accès internet). Écrit dans rag/corpus/web/ au même
format que les fiches maison. Pensez à relancer `python -m rag.ingest` ensuite.

Les pages longues (PEP 8, tutoriel) sont découpées automatiquement par section
(`## `) puis par fenêtres de mots lors de l'indexation.
"""
from __future__ import annotations

import re
import sys

import requests
from bs4 import BeautifulSoup

from .config import settings

PAGES = [
    ("python_errors", "Python docs : erreurs et exceptions",
     "https://docs.python.org/3/tutorial/errors.html"),
    ("python_controlflow", "Python docs : structures de contrôle et fonctions",
     "https://docs.python.org/3/tutorial/controlflow.html"),
    ("python_datastructures", "Python docs : structures de données",
     "https://docs.python.org/3/tutorial/datastructures.html"),
    ("python_constants", "Python docs : constantes (None)",
     "https://docs.python.org/3/library/constants.html"),
    ("pep8_official", "PEP 8 : guide de style", "https://peps.python.org/pep-0008/"),
    ("pytest_getting_started", "pytest : premiers pas",
     "https://docs.pytest.org/en/stable/getting-started.html"),
    ("pytest_assert", "pytest : assertions",
     "https://docs.pytest.org/en/stable/how-to/assert.html"),
]


def html_to_markdown(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()
    main = soup.find("main") or soup.find("div", {"role": "main"}) or soup.body or soup
    out: list[str] = []
    for el in main.find_all(["h1", "h2", "h3", "p", "pre", "li"]):
        if el.name in ("h1", "h2", "h3"):
            txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).rstrip("¶").strip()
            if txt:
                out.append(f"\n## {txt}\n")
        elif el.name == "pre":
            out.append("```\n" + el.get_text() + "\n```")
        else:
            txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
            if txt:
                out.append(txt)
    return "\n".join(out)


def main() -> None:
    dest = settings.corpus_dir / "web"
    dest.mkdir(parents=True, exist_ok=True)
    for stem, title, url in PAGES:
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "code-mentor/0.2 (student project)"})
            r.raise_for_status()
        except requests.RequestException as e:
            print(f"[ECHEC] {url} : {e}", file=sys.stderr)
            continue
        body = html_to_markdown(r.text)
        (dest / f"{stem}.md").write_text(
            f"---\ntitle: {title}\nsource: Documentation officielle\nurl: {url}\n---\n{body}\n",
            encoding="utf-8")
        print(f"[OK] {stem} ({len(body.split())} mots)")


if __name__ == "__main__":
    main()
