"""Intégration avec le module de Latifa, hors ligne : son LLM est remplacé par une réponse fixe.

Vérifie que ce que reçoit l'avatar est cohérent : pointage, gestes, affirmations sans preuve.
Les scores utilisés sont ceux du vrai baseline de Chaimae (ligne 3 : 0,035 ; ligne 2 : 0,019).
"""
import adapters  # importe config, donc fixe RAG_LINE_FALLBACK_MIN avant rag.config

adapters._ensure_on_path(adapters.ROOT_DIR)


from agent import strip_meta  # noqa: E402
from rag.mentor import Mentor  # noqa: E402

BUGGY = "def somme(n):\n    total = 0\n    for i in range(n + 1):\n        total += i\n    return total\n"
CLS = {"label": "wrong_operator", "confidence": 0.408, "probs": {}, "abstain": False,
       "suspect_lines": [{"line": 3, "score": 0.035}, {"line": 2, "score": 0.019}]}
DOCS = [{"id": "wrong_operator#0", "title": "Mauvais opérateur", "source": "fiche", "url": "",
         "text": "Un opérateur a été remplacé.", "score": 0.7}]
NO_TESTS = {"executed": False, "passed": 0, "failed": 0, "exit_code": None, "log": "", "sha256": ""}
WITH_PROOF = {"executed": True, "passed": 3, "failed": 0, "exit_code": 0, "log": "3 passed", "sha256": "ab"}


class FakeLLM:
    def __init__(self, reply):
        self.reply = reply

    def chat_json(self, messages):
        return self.reply


def explain(reply, report=NO_TESTS):
    findings = adapters.to_rag_findings({"cls": CLS, "static": []})
    mentor = Mentor(FakeLLM(reply), prompt_version="v3", line_guard=True)
    out, _ = mentor.explain_with_meta(BUGGY, findings, DOCS, [], "fr", report, "pourquoi ?")
    return out


def test_pointage_meme_si_le_llm_ne_designe_aucune_ligne():
    out = explain({"speech": "Regarde la boucle.", "display_md": "Explication.",
                   "highlight_lines": [], "gesture": "explain", "emotion": "neutral", "sources": []})
    assert out["highlight_lines"] == [3]
    assert out["gesture"] == "point"


def test_lignes_hors_candidates_sont_ecartees():
    out = explain({"speech": "Regarde la ligne 9.", "display_md": "Explication.",
                   "highlight_lines": [9], "gesture": "point", "emotion": "neutral", "sources": []})
    assert 9 not in out["highlight_lines"]


def test_affirmation_de_tests_sans_preuve_est_remplacee():
    out = explain({"speech": "Les tests passent, le code est correct.", "display_md": "Tout est vert.",
                   "highlight_lines": [3], "gesture": "point", "emotion": "happy", "sources": []})
    assert "passent" not in out["speech"]


def test_affirmation_avec_preuve_est_conservee():
    out = explain({"speech": "Les tests passent.", "display_md": "3 réussis.",
                   "highlight_lines": [], "gesture": "explain", "emotion": "happy", "sources": []},
                  report=WITH_PROOF)
    assert out["speech"] == "Les tests passent."


def test_sources_hors_contexte_sont_supprimees():
    out = explain({"speech": "Explication.", "display_md": "x", "highlight_lines": [3],
                   "gesture": "point", "emotion": "neutral",
                   "sources": ["wrong_operator#0", "inventee#9"]})
    assert out["sources"] == ["wrong_operator#0"]


def test_strip_meta_retire_les_metadonnees_recopiees():
    texte = "### Problème\nLa boucle va trop loin.\ngesture: point, emotion: concerned\nsources: [x]"
    assert "gesture:" not in strip_meta(texte)
    assert "La boucle va trop loin." in strip_meta(texte)


def test_seuil_de_repli_permet_le_pointage_avec_le_baseline():
    from rag.config import settings as rag_settings
    assert rag_settings.line_fallback_min <= 0.035
