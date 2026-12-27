"""Le mentor : construit le prompt, appelle le LLM, puis VALIDE et NETTOIE la réponse.

Principe d'ingénierie : on ne fait jamais confiance à la sortie d'un LLM. Tout ce
que l'avatar reçoit passe par `sanitize_reply`, une fonction pure (donc testable)
qui garantit les invariants du contrat :

  1. highlight_lines ⊆ lignes candidates (modèle de Chaimae + analyse statique de Siham)
  2. sources ⊆ ids d'extraits réellement fournis au LLM        (pas de citation inventée)
  3. gesture / emotion ∈ listes connues de l'avatar
  4. speech court, sans markdown ni code                        (lisible à voix haute)
  5. aucune affirmation « les tests passent » sans rapport d'exécution

Les violations sont comptées dans `meta` : elles mesurent la fiabilité BRUTE du
LLM et alimentent l'évaluation (evaluation/eval_generation.py).
"""
from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass, field
from functools import lru_cache

from .config import settings
from .llm import LLMClient, LLMError, OllamaClient
from .prompts import (DEFAULT_PROMPT_VERSION, LABEL_HINTS, LLM_DOWN, NO_TEST_PROOF,
                      shows_scores, system_prompt)
from .schemas import EMOTIONS, GESTURES, Findings, MentorReply, RetrievedDoc
from .text_utils import normalize

REQUIRED_KEYS = ("speech", "display_md", "highlight_lines", "gesture", "emotion", "sources")


# ===========================================================================
# 1. Construction de la requête de recherche et des lignes autorisées
# ===========================================================================
def candidate_lines(findings: Findings) -> list[int]:
    """Lignes que l'avatar a le droit de désigner : union modèle + analyse statique."""
    lines: set[int] = set()
    for s in (findings.get("cls") or {}).get("suspect_lines", []) or []:
        lines.add(int(s["line"]))
    for a in findings.get("static") or []:
        lines.add(int(a["line"]))
    return sorted(lines)


def ranked_candidates(findings: Findings) -> list[tuple[int, float | None]]:
    """Lignes candidates classées de la plus à la moins suspecte : [(ligne, score ou None)].

    Les lignes avec score (modèle de Chaimae) passent d'abord, par score décroissant ; les
    lignes signalées seulement par l'analyse statique (sans score) suivent, par numéro.
    """
    scores: dict[int, float | None] = {}
    for s in (findings.get("cls") or {}).get("suspect_lines", []) or []:
        line, score = int(s["line"]), float(s.get("score", 0.0))
        scores[line] = max(score, scores.get(line) or 0.0)
    for a in findings.get("static") or []:
        scores.setdefault(int(a["line"]), None)
    scored = sorted(((l, s) for l, s in scores.items() if s is not None), key=lambda x: (-x[1], x[0]))
    unscored = sorted((l, None) for l, s in scores.items() if s is None)
    return scored + unscored


def build_query(question: str, findings: Findings, history: list[dict] | None = None) -> str:
    """Requête de recherche = question (+ contexte si c'est un simple suivi) + indices de classe.

    « pourquoi ? » seul est inutilisable pour la recherche : on lui ajoute la
    dernière question de l'élève. Les indices de classe (LABEL_HINTS) injectent le
    vocabulaire du bug diagnostiqué, ce qui aide surtout BM25.
    """
    q = (question or "").strip()
    if len(q.split()) < 4 and history:
        previous = [m["content"] for m in history if m.get("role") == "user"]
        if previous:
            q = f"{previous[-1]} {q}".strip()
    hint = LABEL_HINTS.get(((findings or {}).get("cls") or {}).get("label", ""), "")
    return " ".join(part for part in (q, hint) if part) or "bonnes pratiques Python"


# ===========================================================================
# 2. Prompt utilisateur
# ===========================================================================
def number_code(code: str) -> str:
    return "\n".join(f"{i} | {line}" for i, line in enumerate(code.split("\n"), 1))


def render_user_message(code: str, findings: Findings, docs: list[RetrievedDoc] | None,
                        test_report: dict | None, question: str, lang: str,
                        show_scores: bool = False) -> str:
    """Message utilisateur structuré. `docs=None` -> section documentation absente (ablation).

    `show_scores=True` (prompt v3) classe les lignes candidates par suspicion et affiche les
    scores ; sinon (v2) seule la liste de numéros est donnée, comme dans la première version.
    """
    cls = findings.get("cls") or {}
    parts = [f"LANGUE: {lang}", "CODE:", number_code(code), "", "ANALYSE:"]
    if cls:
        parts.append(f"- Classe prédite: {cls.get('label')} (confiance {cls.get('confidence')}, "
                     f"abstain={cls.get('abstain', False)})")
    if show_scores:
        ranked = ranked_candidates(findings)
        parts.append(f"- Lignes candidates: {[l for l, _ in ranked] if ranked else 'aucune'}")
        if ranked:
            detail = " ; ".join(f"ligne {l} (suspicion {s:.2f})" if s is not None
                                else f"ligne {l} (alerte statique)" for l, s in ranked)
            parts.append(f"- Détail, de la plus à la moins suspecte : {detail}")
    else:
        cands = candidate_lines(findings)
        parts.append(f"- Lignes candidates: {cands if cands else 'aucune'}")
    for a in findings.get("static") or []:
        parts.append(f"- Alerte statique ligne {a['line']}: {a.get('msg', '')}")

    if docs is not None:
        parts += ["", "DOCUMENTATION:"]
        parts += [f"[{d['id']}] {d['title']} : {d['text']}" for d in docs] or ["(aucun extrait)"]

    parts += ["", "RAPPORT DE TESTS:"]
    if test_report and test_report.get("executed"):
        parts.append(f"{test_report.get('passed', 0)} réussis, {test_report.get('failed', 0)} échoués "
                     f"(code de sortie {test_report.get('exit_code')})")
        parts.append((test_report.get("log") or "")[-1500:])
    else:
        parts.append("aucun (les tests n'ont PAS été exécutés)")
    parts += ["", f"QUESTION: {question or 'Peux-tu relire mon code ?'}"]
    return "\n".join(parts)


# ===========================================================================
# 3. Validation et nettoyage de la sortie du LLM (fonctions pures)
# ===========================================================================
@dataclass
class Violations:
    """Écarts constatés entre la sortie BRUTE du LLM et le contrat."""
    missing_keys: int = 0
    invalid_lines: int = 0
    invalid_sources: int = 0
    bad_gesture: bool = False
    bad_emotion: bool = False
    speech_cleaned: bool = False
    unproven_test_claim: bool = False
    # Actions du garde-fou de lignes (ne comptent PAS comme erreur du LLM) :
    lines_narrowed: bool = False     # le LLM désignait plusieurs lignes, on a gardé la plus suspecte
    lines_fallback: bool = False     # le LLM n'a désigné aucune ligne valide, on a pris le 1er suspect
    llm_lines: list = field(default_factory=list)   # lignes valides du LLM AVANT le garde-fou


# « tests passed / réussis / نجح » : détecté sur le texte normalisé (sans accents).
_CLAIM = re.compile(
    r"(?:tests?|pytest|اختبار\w*).{0,50}?(?:pass(?:ed|ent|es)?\b|reussi\w*|succes|\bok\b|\bgreen\b|نجح\w*|مرت)"
    r"|(?:pass(?:ed|ent)|reussi\w*|نجح\w*).{0,30}?(?:tests?|اختبار\w*)")


def claims_tests_pass(text: str) -> bool:
    return bool(_CLAIM.search(normalize(text)))


def _as_line(x) -> int | None:
    if isinstance(x, bool):
        return None
    if isinstance(x, int):
        return x
    if isinstance(x, float) and x.is_integer():
        return int(x)
    if isinstance(x, str) and x.strip().isdigit():
        return int(x.strip())
    return None


def clean_speech(text: str, max_chars: int, max_sentences: int) -> tuple[str, bool]:
    """Retire markdown et code, limite le nombre de phrases et la longueur.

    Retourne (texte nettoyé, a_été_modifié). Un texte modifié signale que le LLM
    n'a pas respecté la consigne « speech lisible à voix haute ».
    """
    original = re.sub(r"\s+", " ", text or "").strip()
    t = re.sub(r"```.*?```", " ", text or "", flags=re.S)
    t = re.sub(r"[`*#_>]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    sentences = re.split(r"(?<=[.!?؟…])\s+", t)
    if len(sentences) > max_sentences:
        t = " ".join(sentences[:max_sentences])
    if len(t) > max_chars:
        t = t[:max_chars].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return t, t != original


def guard_lines(lines: list[int], ranked: list[tuple[int, float | None]], *,
                margin: float, fallback_min: float) -> tuple[list[int], bool, bool]:
    """Garde-fou déterministe sur les lignes désignées : (lignes, rétrécies?, repli?).

    Le petit LLM local désigne souvent la ligne fautive ET le leurre. Le classifieur a déjà
    classé les lignes par suspicion : on s'appuie sur ce classement plutôt que sur le LLM.
      - plusieurs lignes avec score -> on garde celles dont le score est à moins de `margin`
        de la meilleure (donc plusieurs lignes seulement si elles sont vraiment à égalité) ;
      - les lignes SANS score (analyse statique seule) ne sont jamais retirées ;
      - aucune ligne valide -> repli sur la ligne n°1 si son score atteint `fallback_min`.
    Sans aucun score (ranked vide de scores), la fonction ne change rien.
    """
    scores = {l: s for l, s in ranked if s is not None}
    if not scores:
        return lines, False, False
    if not lines:
        top_line, top_score = max(scores.items(), key=lambda x: (x[1], -x[0]))
        return ([top_line], False, True) if top_score >= fallback_min else (lines, False, False)
    scored = [l for l in lines if l in scores]
    if len(scored) < 2:
        return lines, False, False
    best = max(scores[l] for l in scored)
    keep = {l for l in scored if scores[l] >= best - margin}
    kept = sorted(keep | {l for l in lines if l not in scores})
    return kept, kept != lines, False


def sanitize_reply(raw: dict, allowed_lines: set[int], allowed_sources: set[str], *,
                   tests_executed: bool, lang: str = "fr",
                   ranked: list[tuple[int, float | None]] | None = None,
                   guard: bool = False) -> tuple[MentorReply, Violations]:
    v = Violations(missing_keys=sum(1 for k in REQUIRED_KEYS if k not in raw))

    # -- lignes : on garde seulement celles qui sont candidates --------------
    raw_lines = raw.get("highlight_lines")
    parsed = [_as_line(x) for x in raw_lines] if isinstance(raw_lines, list) else []
    parsed = [x for x in parsed if x is not None]
    lines = sorted({x for x in parsed if x in allowed_lines})
    v.invalid_lines = len(set(parsed) - set(lines))
    v.llm_lines = list(lines)
    if guard and ranked:
        lines, v.lines_narrowed, v.lines_fallback = guard_lines(
            lines, ranked, margin=settings.line_margin, fallback_min=settings.line_fallback_min)

    # -- sources : uniquement des ids réellement fournis ---------------------
    raw_sources = raw.get("sources") if isinstance(raw.get("sources"), list) else []
    sources = [s for s in dict.fromkeys(raw_sources) if isinstance(s, str) and s in allowed_sources]
    v.invalid_sources = len({s for s in raw_sources if isinstance(s, str)}) - len(sources) \
        + sum(1 for s in raw_sources if not isinstance(s, str))

    # -- gestes et émotions --------------------------------------------------
    gesture = raw.get("gesture")
    v.bad_gesture = gesture not in GESTURES
    gesture = gesture if not v.bad_gesture else "explain"
    emotion = raw.get("emotion")
    v.bad_emotion = emotion not in EMOTIONS
    emotion = emotion if not v.bad_emotion else "neutral"
    # Cohérence : on pointe si et seulement si une ligne est désignée.
    if lines:
        gesture = "point"
    elif gesture == "point":
        gesture = "explain"

    # -- texte ---------------------------------------------------------------
    speech, v.speech_cleaned = clean_speech(str(raw.get("speech", "")),
                                            settings.max_speech_chars, settings.max_speech_sentences)
    display_md = str(raw.get("display_md", ""))

    # -- jamais d'affirmation sur des tests non exécutés ----------------------
    if not tests_executed:
        if claims_tests_pass(speech) or claims_tests_pass(display_md):
            v.unproven_test_claim = True
            speech = NO_TEST_PROOF.get(lang, NO_TEST_PROOF["en"])
            display_md = "\n".join(l for l in display_md.split("\n") if not claims_tests_pass(l))

    reply: MentorReply = {"speech": speech or "Voyons cela ensemble.", "display_md": display_md,
                          "highlight_lines": lines, "gesture": gesture, "emotion": emotion,
                          "sources": sources}
    return reply, v


# ===========================================================================
# 4. Le mentor
# ===========================================================================
class Mentor:
    def __init__(self, llm: LLMClient, history_turns: int | None = None,
                 prompt_version: str | None = None, line_guard: bool | None = None):
        self.llm = llm
        self.line_guard = settings.line_guard if line_guard is None else line_guard
        self.history_turns = settings.history_turns if history_turns is None else history_turns
        self.prompt_version = prompt_version or DEFAULT_PROMPT_VERSION
        system_prompt(self.prompt_version, True, "fr")   # échoue tout de suite si la version est inconnue

    def explain_with_meta(self, code: str, findings: Findings, docs: list[RetrievedDoc],
                          history: list[dict] | None = None, lang: str = "fr",
                          test_report: dict | None = None, question: str = "",
                          use_docs: bool = True) -> tuple[MentorReply, dict]:
        """Retourne (réponse validée, méta de mesure).

        `use_docs=False` désactive le RAG (prompt et documents) : sert de base de
        comparaison pour démontrer l'apport du RAG.
        """
        history = [m for m in (history or []) if m.get("role") in ("user", "assistant")]
        system = system_prompt(self.prompt_version, use_docs, lang)
        used_docs = docs if use_docs else None
        messages = [{"role": "system", "content": system}]
        messages += [{"role": m["role"], "content": m["content"]}
                     for m in history[-2 * self.history_turns:]]
        messages.append({"role": "user", "content": render_user_message(
            code, findings, used_docs, test_report, question, lang,
            show_scores=shows_scores(self.prompt_version))})

        tests_executed = bool(test_report and test_report.get("executed"))
        t0 = time.perf_counter()
        try:
            raw = self.llm.chat_json(messages)
            error = None
        except LLMError as e:
            raw, error = None, str(e)
        latency = time.perf_counter() - t0

        meta = {"latency_s": round(latency, 3), "n_docs": len(docs) if use_docs else 0,
                "prompt_chars": sum(len(m["content"]) for m in messages), "error": error,
                "violations": None}
        if raw is None:
            return {"speech": LLM_DOWN.get(lang, LLM_DOWN["en"]), "display_md": f"Erreur LLM : {error}",
                    "highlight_lines": [], "gesture": "idle", "emotion": "concerned",
                    "sources": []}, meta

        allowed_sources = {d["id"] for d in docs} if use_docs else set()
        reply, violations = sanitize_reply(raw, set(candidate_lines(findings)), allowed_sources,
                                           tests_executed=tests_executed, lang=lang,
                                           ranked=ranked_candidates(findings), guard=self.line_guard)
        meta["violations"] = asdict(violations)
        # Sortie BRUTE du LLM (avant filtrage) : indispensable pour comprendre POURQUOI une
        # ligne ou une source a été rejetée, au lieu de ne voir que le résultat nettoyé.
        meta["raw"] = {"highlight_lines": raw.get("highlight_lines"), "sources": raw.get("sources")}
        meta["prompt_version"] = self.prompt_version
        return reply, meta

    def explain(self, *args, **kwargs) -> MentorReply:
        return self.explain_with_meta(*args, **kwargs)[0]


# ===========================================================================
# 5. API publique du contrat
# ===========================================================================
@lru_cache(maxsize=1)
def _default_mentor() -> Mentor:
    return Mentor(OllamaClient())


def explain(code: str, findings: Findings, docs: list[RetrievedDoc],
            history: list[dict] | None = None, lang: str = "fr",
            test_report: dict | None = None, question: str = "") -> MentorReply:
    """Point d'entrée utilisé par l'agent de Siham (signature figée du contrat)."""
    return _default_mentor().explain(code, findings, docs, history, lang, test_report, question)
