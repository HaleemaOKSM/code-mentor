"""Couche 2 : adaptateurs de Chaimae et Latifa, testés sans leurs modèles (Detector simulé)."""
import adapters


class FakeDetector:
    def __init__(self, result):
        self.result = result

    def analyze(self, source):
        return self.result


def use(monkeypatch, result):
    monkeypatch.setattr(adapters, "_detector", lambda: FakeDetector(result))


def test_defaut_detecte(monkeypatch):
    use(monkeypatch, {"status": "ok", "is_defective": True, "defect_probability": 0.9,
                      "defect_type": "off_by_one", "type_confidence": 0.8,
                      "suspicious_lines": [{"line": 4, "code": "x", "score": 0.6}]})
    c = adapters.classify_defect("code")
    assert c["label"] == "off_by_one"
    assert c["confidence"] == 0.8
    assert c["abstain"] is False
    assert c["suspect_lines"] == [{"line": 4, "score": 0.6}]


def test_code_correct(monkeypatch):
    use(monkeypatch, {"status": "ok", "is_defective": False, "defect_probability": 0.1,
                      "defect_type": None, "type_confidence": None, "suspicious_lines": []})
    c = adapters.classify_defect("code")
    assert c["label"] == "correct" and c["confidence"] == 0.9 and c["suspect_lines"] == []


def test_abstention_dans_la_bande(monkeypatch):
    use(monkeypatch, {"status": "ok", "is_defective": True, "defect_probability": 0.5,
                      "defect_type": "wrong_operator", "type_confidence": 0.5, "suspicious_lines": []})
    assert adapters.classify_defect("code")["abstain"] is True


def test_erreur_de_syntaxe(monkeypatch):
    use(monkeypatch, {"status": "syntax_error", "line": 2, "message": "invalid syntax"})
    c = adapters.classify_defect("def f(:")
    assert c["label"] == "syntax_error" and c["error"]["line"] == 2


def test_libelles_de_chaimae_traduits_pour_latifa():
    f = adapters.to_rag_findings({"cls": {"label": "wrong_comparison", "suspect_lines": []}, "static": []})
    assert f["cls"]["label"] == "wrong_condition"
    assert f["cls"]["model_label"] == "wrong_comparison"


def test_libelle_identique_non_modifie():
    f = adapters.to_rag_findings({"cls": {"label": "off_by_one"}, "static": []})
    assert f["cls"]["label"] == "off_by_one" and "model_label" not in f["cls"]
