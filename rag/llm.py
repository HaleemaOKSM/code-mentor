"""Clients LLM : Ollama (réel, gratuit, local) et FakeLLM (tests).

Le mentor ne dépend que du protocole `LLMClient` : on peut donc le tester sans
LLM, et changer de modèle (llama3.2, qwen2.5-coder, ...) par configuration.
"""
from __future__ import annotations

import json
import re
import time
from typing import Callable, Protocol

import requests

from .config import settings


class LLMError(RuntimeError):
    """Le LLM est injoignable ou n'a pas produit de JSON exploitable."""


class LLMClient(Protocol):
    def chat_json(self, messages: list[dict]) -> dict: ...


def parse_json_loose(text: str) -> dict:
    """Extrait un objet JSON d'une sortie de LLM, même entourée de texte ou de ```json.

    Les petits modèles ajoutent parfois une phrase avant/après le JSON : on
    retrouve donc le premier objet équilibré `{...}` (en ignorant les accolades
    situées dans des chaînes).
    """
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        if start < 0:
            raise ValueError("Aucun objet JSON dans la réponse")
        depth, in_str, escape = 0, False, False
        for pos in range(start, len(text)):
            ch = text[pos]
            if in_str:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    value = json.loads(text[start:pos + 1])
                    break
        else:
            raise ValueError("Objet JSON non terminé")
    if not isinstance(value, dict):
        raise ValueError("Le JSON n'est pas un objet")
    return value


class OllamaClient:
    """Client Ollama (https://ollama.com), 100 % local et gratuit.

    `format: "json"` contraint la sortie à du JSON valide ; `seed` et une faible
    température rendent les évaluations reproductibles.
    """

    def __init__(self, model: str | None = None, url: str | None = None, timeout: int | None = None,
                 temperature: float | None = None, seed: int | None = None,
                 max_tokens: int | None = None, retries: int = 1):
        self.model = model or settings.llm_model
        self.url = (url or settings.ollama_url).rstrip("/")
        self.timeout = timeout or settings.llm_timeout_s
        self.options = {"temperature": settings.llm_temperature if temperature is None else temperature,
                        "seed": settings.llm_seed if seed is None else seed,
                        "num_predict": max_tokens or settings.llm_max_tokens}
        self.retries = retries

    def health(self) -> bool:
        """Ollama répond-il et le modèle est-il téléchargé ?"""
        try:
            tags = requests.get(f"{self.url}/api/tags", timeout=5).json()
            return any(m["name"].split(":")[0] == self.model.split(":")[0]
                       and (":" not in self.model or m["name"] == self.model)
                       for m in tags.get("models", []))
        except (requests.RequestException, ValueError, KeyError):
            return False

    def chat_json(self, messages: list[dict]) -> dict:
        last: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                r = requests.post(f"{self.url}/api/chat", timeout=self.timeout, json={
                    "model": self.model, "messages": messages, "stream": False,
                    "format": "json", "options": self.options})
                r.raise_for_status()
                return parse_json_loose(r.json()["message"]["content"])
            except (requests.RequestException, ValueError, KeyError) as e:
                last = e
                time.sleep(0.5 * (attempt + 1))
        raise LLMError(f"{type(last).__name__}: {last}")


class FakeLLM:
    """LLM factice : renvoie une réponse fixe, ou le résultat d'une fonction des messages."""

    def __init__(self, reply: dict | Callable[[list[dict]], dict]):
        self._reply = reply
        self.calls: list[list[dict]] = []

    def chat_json(self, messages: list[dict]) -> dict:
        self.calls.append(messages)
        return self._reply(messages) if callable(self._reply) else dict(self._reply)
