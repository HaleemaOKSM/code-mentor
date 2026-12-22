import numpy as np

from rag.bm25 import BM25
from rag.text_utils import detect_language, normalize, tokenize


def test_normalize_removes_accents_and_arabic_marks():
    assert normalize("Éléphant À LA plage") == "elephant a la plage"
    assert normalize("مَرْحَبًا") == normalize("مرحبا")
    assert normalize("أحمد") == normalize("احمد")  # variantes de l'alef fusionnées


def test_tokenize_keeps_python_keywords_and_drops_stopwords():
    toks = tokenize("Pourquoi is None dans la boucle for ?")
    assert "none" in toks and "is" in toks and "for" in toks
    assert "pourquoi" not in toks and "la" not in toks


def test_light_stemming_merges_plurals():
    assert tokenize("boucles") == tokenize("boucle")
    assert tokenize("tests") == tokenize("test")


def test_detect_language():
    assert detect_language("لماذا تظهر لي رسالة خطأ؟") == "ar"
    assert detect_language("Pourquoi ma boucle est fausse dans mon code ?") == "fr"
    assert detect_language("Why does my loop skip the last element?") == "en"


def test_bm25_ranks_matching_document_first():
    corpus = [["python", "range", "boucle"], ["pytest", "assert", "test"], ["none", "attribute", "error"]]
    bm = BM25().fit(corpus)
    scores = bm.scores(["range", "boucle"])
    assert int(np.argmax(scores)) == 0
    assert scores[1] == 0 and scores[2] == 0


def test_bm25_rare_terms_weigh_more_than_common_ones():
    corpus = [["a", "rare"], ["a", "b"], ["a", "c"], ["a", "d"]]
    bm = BM25().fit(corpus)
    assert bm.scores(["rare"])[0] > bm.scores(["a"])[0]


def test_bm25_unknown_term_scores_zero():
    assert BM25().fit([["x"], ["y"]]).scores(["zzz"]).sum() == 0
