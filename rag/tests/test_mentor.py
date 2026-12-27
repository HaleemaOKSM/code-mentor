import pytest

from rag.llm import FakeLLM, LLMError, parse_json_loose
from rag.mentor import (Mentor, build_query, candidate_lines, claims_tests_pass, clean_speech,
                        ranked_candidates, render_user_message, sanitize_reply)
from rag.prompts import shows_scores, system_prompt

FINDINGS = {"cls": {"label": "off_by_one", "confidence": 0.9, "abstain": False,
                    "suspect_lines": [{"line": 3, "score": 0.6}]},
            "static": [{"line": 4, "msg": "x"}]}
DOCS = [{"id": "off_by_one#0", "doc_id": "off_by_one", "title": "t", "source": "s", "url": "",
         "text": "range s'arrête à n-1", "score": 1.0}]
GOOD = {"speech": "Regarde la ligne 3.", "display_md": "ok", "highlight_lines": [3], "gesture": "point",
        "emotion": "concerned", "sources": ["off_by_one#0"]}


# ------------------------------- JSON tolérant ---------------------------------
def test_parse_json_loose_variants():
    assert parse_json_loose('{"a": 1}') == {"a": 1}
    assert parse_json_loose('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json_loose('Voici : {"a": "x}y", "b": {"c": 2}} merci') == {"a": "x}y", "b": {"c": 2}}
    for bad in ("pas de json", '{"a": 1', "[1, 2]"):
        with pytest.raises(ValueError):
            parse_json_loose(bad)


# ------------------------------- lignes et requête ------------------------------
def test_candidate_lines_union_model_and_static():
    assert candidate_lines(FINDINGS) == [3, 4]
    assert candidate_lines({}) == []


def test_build_query_adds_hint_and_context_for_followups():
    q = build_query("pourquoi ?", FINDINGS, [{"role": "user", "content": "IndexError dans ma boucle"}])
    assert "IndexError dans ma boucle" in q and "range" in q
    assert "bonnes pratiques" in build_query("", {}, None)


# ------------------------------- sanitize : les 5 invariants ---------------------
def test_invariant_lines_must_be_candidates():
    raw = dict(GOOD, highlight_lines=[3, 99, "4", 3.0, True, "x"])
    reply, v = sanitize_reply(raw, {3, 4}, {"off_by_one#0"}, tests_executed=False)
    assert reply["highlight_lines"] == [3, 4]
    assert v.invalid_lines == 1  # seul 99 est une vraie ligne inventée (True et "x" ne sont pas des lignes)


def test_invariant_sources_must_have_been_provided():
    raw = dict(GOOD, sources=["off_by_one#0", "inventé#9", 5])
    reply, v = sanitize_reply(raw, {3}, {"off_by_one#0"}, tests_executed=False)
    assert reply["sources"] == ["off_by_one#0"] and v.invalid_sources == 2


def test_invariant_gesture_consistent_with_lines():
    r1, v1 = sanitize_reply(dict(GOOD, gesture="dance", emotion="angry"), {3}, set(), tests_executed=False)
    assert r1["gesture"] == "point" and r1["emotion"] == "neutral" and v1.bad_gesture and v1.bad_emotion
    r2, _ = sanitize_reply(dict(GOOD, highlight_lines=[]), {3}, set(), tests_executed=False)
    assert r2["gesture"] == "explain"            # on ne pointe pas dans le vide


def test_invariant_speech_is_short_and_plain():
    long = "Phrase un. Phrase deux. Phrase trois. Phrase quatre. " + "x" * 600
    text, changed = clean_speech("**Gras** et `code` " + long, 400, 3)
    assert changed and "*" not in text and "`" not in text
    assert len(text) <= 401 and text.count(".") <= 3
    assert clean_speech("Une phrase simple.", 400, 3) == ("Une phrase simple.", False)


@pytest.mark.parametrize("text", ["Tous les tests passent !", "Les tests ont réussi.", "All tests passed.",
                                  "pytest is green, tests pass", "نجحت جميع الاختبارات"])
def test_unproven_claim_detected(text):
    assert claims_tests_pass(text)


@pytest.mark.parametrize("text", ["Écris un test avec pytest.", "Run the tests to check.", "Voici le code."])
def test_innocent_text_not_flagged(text):
    assert not claims_tests_pass(text)


def test_invariant_no_test_claim_without_execution():
    raw = dict(GOOD, speech="Super, tous les tests passent !", display_md="Correction.\nLes tests ont réussi.")
    reply, v = sanitize_reply(raw, {3}, set(), tests_executed=False, lang="fr")
    assert v.unproven_test_claim and "exécuté" in reply["speech"]
    assert "réussi" not in reply["display_md"] and "Correction." in reply["display_md"]
    # Avec une exécution réelle, l'affirmation est autorisée.
    reply2, v2 = sanitize_reply(raw, {3}, set(), tests_executed=True)
    assert not v2.unproven_test_claim and "passent" in reply2["speech"]


def test_missing_keys_counted():
    _, v = sanitize_reply({"speech": "x"}, set(), set(), tests_executed=False)
    assert v.missing_keys == 5


# ------------------------------- Mentor de bout en bout (FakeLLM) -----------------
def test_mentor_end_to_end_and_prompt_content():
    llm = FakeLLM(GOOD)
    reply, meta = Mentor(llm).explain_with_meta("a\nb\nc\nd", FINDINGS, DOCS, [], "fr", None, "Pourquoi ?")
    assert reply["highlight_lines"] == [3] and reply["sources"] == ["off_by_one#0"]
    assert meta["error"] is None and meta["violations"]["invalid_lines"] == 0
    system, user = llm.calls[0][0]["content"], llm.calls[0][-1]["content"]
    assert "UNIQUEMENT" in system and "[off_by_one#0]" in user
    assert "3 | c" in user                                   # code numéroté
    assert "PAS été exécutés" in user                        # preuve de tests absente signalée


def test_mentor_without_rag_has_no_documentation_and_no_sources():
    llm = FakeLLM(GOOD)
    reply, meta = Mentor(llm).explain_with_meta("a\nb\nc", FINDINGS, DOCS, [], "fr", None, "?", use_docs=False)
    assert "DOCUMENTATION" not in llm.calls[0][-1]["content"]
    assert reply["sources"] == [] and meta["n_docs"] == 0


def test_mentor_history_is_truncated_and_filtered():
    llm = FakeLLM(GOOD)
    history = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"m{i}"} for i in range(30)]
    history.append({"role": "system", "content": "intrus"})
    Mentor(llm, history_turns=2).explain_with_meta("a", FINDINGS, DOCS, history)
    contents = [m["content"] for m in llm.calls[0]]
    assert "intrus" not in contents and "m29" in contents and "m0" not in contents
    assert len(llm.calls[0]) == 1 + 4 + 1                    # système + 4 messages d'historique + question


def test_mentor_survives_llm_failure():
    def boom(_):
        raise LLMError("down")
    reply, meta = Mentor(FakeLLM(boom)).explain_with_meta("a", FINDINGS, DOCS, [], "fr")
    assert reply["gesture"] == "idle" and reply["highlight_lines"] == [] and meta["error"] == "down"


# ------------------------------- prompt v2 / v3 ----------------------------------
SCORED = {"cls": {"label": "off_by_one", "confidence": 0.9, "abstain": False,
                  "suspect_lines": [{"line": 1, "score": 0.3}, {"line": 3, "score": 0.7}]},
          "static": [{"line": 2, "msg": "x"}]}


def test_ranked_candidates_scored_first_by_descending_score_then_static():
    assert ranked_candidates(SCORED) == [(3, 0.7), (1, 0.3), (2, None)]


def test_v3_shows_scores_and_v2_does_not():
    assert shows_scores("v3") and not shows_scores("v2")
    v3 = render_user_message("a\nb\nc", SCORED, None, None, "?", "fr", show_scores=True)
    v2 = render_user_message("a\nb\nc", SCORED, None, None, "?", "fr", show_scores=False)
    assert "ligne 3 (suspicion 0.70)" in v3 and "Lignes candidates: [3" in v3
    assert "suspicion" not in v2


def test_mentor_prompt_version_changes_what_the_llm_sees():
    for version, expected in (("v3", True), ("v2", False)):
        llm = FakeLLM(GOOD)
        Mentor(llm, prompt_version=version).explain_with_meta("a\nb\nc", SCORED, DOCS, [], "fr")
        assert ("suspicion" in llm.calls[0][-1]["content"]) is expected


def test_meta_contains_raw_llm_output_before_filtering():
    llm = FakeLLM(dict(GOOD, highlight_lines=[3, 99]))
    reply, meta = Mentor(llm).explain_with_meta("a\nb\nc", SCORED, DOCS, [], "fr")
    assert meta["raw"]["highlight_lines"] == [3, 99] and reply["highlight_lines"] == [3]
    assert meta["violations"]["invalid_lines"] == 1


def test_unknown_prompt_version_raises():
    with pytest.raises(ValueError):
        Mentor(FakeLLM(GOOD), prompt_version="v9")
    with pytest.raises(ValueError):
        system_prompt("v9", True, "fr")


# ------------------------------- garde-fou de lignes ------------------------------
from rag.mentor import guard_lines  # noqa: E402

RANKED = [(3, 0.7), (1, 0.3), (2, None)]


def test_guard_drops_decoy_when_scores_differ_clearly():
    assert guard_lines([1, 3], RANKED, margin=0.15, fallback_min=0.5) == ([3], True, False)


def test_guard_keeps_lines_with_close_scores():
    ranked = [(3, 0.7), (1, 0.65)]
    assert guard_lines([1, 3], ranked, margin=0.15, fallback_min=0.5) == ([1, 3], False, False)


def test_guard_never_removes_static_only_lines():
    assert guard_lines([1, 2, 3], RANKED, margin=0.15, fallback_min=0.5) == ([2, 3], True, False)


def test_guard_fallback_when_llm_gives_no_valid_line():
    assert guard_lines([], RANKED, margin=0.15, fallback_min=0.5) == ([3], False, True)
    assert guard_lines([], [(3, 0.4)], margin=0.15, fallback_min=0.5) == ([], False, False)


def test_guard_is_noop_without_scores():
    assert guard_lines([1, 2], [(1, None), (2, None)], margin=0.15, fallback_min=0.5) == ([1, 2], False, False)
    assert guard_lines([], [], margin=0.15, fallback_min=0.5) == ([], False, False)


def test_mentor_guard_on_off_and_llm_lines_logged():
    both = dict(GOOD, highlight_lines=[1, 3])
    r_on, meta_on = Mentor(FakeLLM(both), line_guard=True).explain_with_meta("a\nb\nc", SCORED, DOCS, [], "fr")
    r_off, meta_off = Mentor(FakeLLM(both), line_guard=False).explain_with_meta("a\nb\nc", SCORED, DOCS, [], "fr")
    assert r_on["highlight_lines"] == [3] and r_on["gesture"] == "point"
    assert meta_on["violations"]["lines_narrowed"] and meta_on["violations"]["llm_lines"] == [1, 3]
    assert r_off["highlight_lines"] == [1, 3] and not meta_off["violations"]["lines_narrowed"]


def test_mentor_fallback_when_highlight_lines_missing():
    raw = {k: v for k, v in GOOD.items() if k != "highlight_lines"}
    reply, meta = Mentor(FakeLLM(raw), line_guard=True).explain_with_meta("a\nb\nc", SCORED, DOCS, [], "fr")
    assert reply["highlight_lines"] == [3] and reply["gesture"] == "point"
    assert meta["violations"]["lines_fallback"] and meta["violations"]["missing_keys"] == 1
