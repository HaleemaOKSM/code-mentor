# Partie 2 : base de connaissances, RAG et dialogue pédagogique

Rôle : transformer un **diagnostic technique** (classe de bug + lignes suspectes) en une
**explication pédagogique fiable, sourcée et exploitable par l'avatar**.
Tout est gratuit et local : numpy, sentence-transformers, Ollama. Aucune clé d'API.

## Architecture

```
question + code + diagnostic (Chaimae) + alertes (Siham)
        │
        ▼
 build_query ──► Retriever ──────────────► docs (≤ 4 extraits sourcés)
                  ├─ BM25 (lexical)  ─┐
                  └─ Dense (E5)      ─┴─► fusion RRF ─► diversité (≤ 2 chunks/fiche)
        │
        ▼
 Mentor.explain ─► prompt ─► LLM (Ollama) ─► sanitize_reply ─► MentorReply
                                              (5 invariants garantis)      │
                                                                           ▼
                                      {speech, display_md, highlight_lines,
                                       gesture, emotion, sources}  ──► avatar
```

## Structure des fichiers

| Fichier | Rôle |
|---|---|
| `config.py` | Tous les paramètres, surchargeables par variables `RAG_*` |
| `schemas.py` | **Le contrat** (types partagés avec Siham et l'avatar) |
| `text_utils.py` | Normalisation, tokenisation FR/EN/AR, détection de langue |
| `loader.py` | Lecture des fiches `.md`, découpage en chunks avec chevauchement |
| `embeddings.py` | E5 multilingue (réel) et embedder de hachage (tests hors-ligne) |
| `bm25.py` | BM25 en numpy pur |
| `index.py` | Construction / sauvegarde / chargement de l'index vectoriel |
| `retriever.py` | Recherche dense, BM25 ou hybride (RRF) + diversité ; **`retrieve()`** |
| `ingest.py` | CLI : construit l'index |
| `fetch_docs.py` | CLI : télécharge la documentation officielle dans `corpus/web/` |
| `llm.py` | Client Ollama, extraction JSON tolérante, `FakeLLM` pour les tests |
| `prompts.py` | Prompts versionnés (avec et sans RAG) |
| `mentor.py` | Prompt, appel LLM, **`sanitize_reply`**, **`explain()`** |
| `mock.py` | Faux `retrieve`/`explain` à donner à Siham |
| `demo.py` | Démo de bout en bout |
| `evaluation/` | Métriques, expériences, graphiques (voir plus bas) |
| `verify_examples.py` | Exécute les exemples des fiches pour prouver qu'ils sont exacts (26 contrôles) |
| `tests/` | 110 tests (code + cohérence des données), sans réseau ni modèle |

## Lancer, dans l'ordre

```bash
pip install -r rag/requirements.txt
ollama pull llama3.2:3b                  # LLM local gratuit
python -m pytest rag/tests -q            # 110 tests : doit tout passer
python -m rag.verify_examples            # 26/26 : les exemples des fiches sont exacts
python -m rag.fetch_docs                 # (option) docs officielles -> corpus/web/
python -m rag.ingest                     # construit l'index (1re fois : télécharge E5, ~120 Mo)
python -m rag.evaluation.eval_retrieval  # graphiques fig1 à fig6 dans rag/results/
ollama serve                             # dans un autre terminal
python -m rag.evaluation.eval_generation # fig7 : avec RAG vs sans RAG
python -m rag.demo                       # démonstration complète
```

## Ce que l'évaluation prouve (et comment lire les graphiques)

| Figure | Question à laquelle elle répond |
|---|---|
| `fig1_retrieval_ablation` | La recherche hybride est-elle meilleure que BM25 seul ou les embeddings seuls ? (Hit@k, MRR, nDCG, IC95 %) |
| `fig2_retrieval_by_language` | Le système marche-t-il aussi en anglais et en arabe alors que le corpus est en français ? |
| `fig3_rank_distribution` | À quel rang apparaît la bonne fiche ? |
| `fig4_confusion` | Quelles fiches sont confondues entre elles ? |
| `fig5_latency` | Combien coûte chaque stratégie (p50, p95) ? |
| `fig6_scope_detection` | Peut-on détecter une question hors sujet ? (AUC, seuil d'abstention conseillé) |
| `fig7_generation_ablation` | Le RAG améliore-t-il la bonne ligne désignée, les concepts, l'ancrage ? |

Définitions : **Hit@k** = la bonne fiche est dans les k premières ; **MRR** = moyenne de 1/rang de
la bonne fiche ; **nDCG@5** = récompense les bonnes fiches placées tôt ; **IC95 %** = intervalle de
confiance bootstrap (si deux barres ont des intervalles qui se chevauchent beaucoup, la différence
n'est pas démontrée) ; **AUC** = probabilité qu'une question Python obtienne un meilleur score
qu'une question hors sujet.

## Rigueur méthodologique (à écrire dans le rapport)

- Les hyper-paramètres de fusion sont réglés sur `dev`, le score final est mesuré sur `test`.
- Chaque système est comparé à une base de référence (ablation) ; la génération est comparée
  avec et sans RAG, avec le même LLM et la même graine : seule la documentation change.
- Le mentor reçoit un diagnostic avec une ligne « leurre » pour tester qu'il désigne la bonne.
- Cinq invariants sont imposés par code (`sanitize_reply`) et mesurés avant nettoyage
  (colonnes `format_ok`, `speech_ok`, `lines_valid`), ce qui donne la fiabilité brute du LLM.

## Limites connues (à citer honnêtement)

1. Les questions de test sont écrites par l'équipe qui a écrit le corpus : les scores sont
   probablement optimistes. **Ajoutez vos propres questions** (et celles de camarades) dans
   `evaluation/data/retrieval_questions.json`.
2. Jeu de test petit : fiez-vous aux intervalles de confiance, pas aux scores seuls.
3. `grounded` est un indicateur lexical, pas une preuve sémantique ; la qualité pédagogique se note
   à la main (champ `human_pedagogy_score_0_10` dans `results/generation_results.json`).
4. Les fichiers `*_HASHING` / `*_FAKE` sont des tests de plomberie : **ne jamais citer leurs chiffres**.
5. Corpus en français : l'arabe repose entièrement sur les embeddings multilingues (BM25 est aveugle
   à l'arabe ici), ce qui est précisément ce que `fig2` mesure.

## Contrat avec l'équipe

```python
from rag.retriever import retrieve      # retrieve(query, k=4) -> list[RetrievedDoc]
from rag.mentor import explain, build_query
# explain(code, findings, docs, history, lang, test_report, question) -> MentorReply
# findings = {"cls": <sortie de classify_defect>, "static": [{"line", "msg"}]}
```
Siham peut utiliser `rag/mock.py` (mêmes signatures) tant que l'index ou Ollama ne sont pas prêts.

## Comparer les versions du prompt (A/B)

```powershell
python -m rag.evaluation.eval_generation --prompt v2    # ancien prompt (sans scores de suspicion)
python -m rag.evaluation.eval_generation --prompt v3    # nouveau prompt (défaut)
python -m rag.evaluation.inspect_generation             # détail cas par cas : lignes brutes du LLM, invalides, sources
```
Attention : les scores du jeu d'évaluation sont synthétiques (cible 0.7, leurre 0.3). Le gain de v3
mesure donc « le LLM sait lire un classement », pas la précision réelle de la détection de lignes.

## Garde-fou sur les lignes désignées (v5)

Le LLM local (3b) désigne souvent la ligne fautive ET le leurre, ou oublie `highlight_lines`.
`mentor.guard_lines` s'appuie sur le classement du classifieur :
- plusieurs lignes avec score -> on garde celles à moins de `RAG_LINE_MARGIN` (0.15) de la meilleure ;
- les lignes sans score (analyse statique seule) ne sont jamais retirées ;
- aucune ligne valide -> repli sur le 1er suspect si son score >= `RAG_LINE_FALLBACK_MIN` (0.5) ;
- désactivable : `RAG_LINE_GUARD=0` ou `--guard off` dans `eval_generation`.

`eval_generation` rapporte deux métriques : `line_f1_llm` (le LLM seul) et `line_f1` (pipeline complet).
Comme les scores d'évaluation sont synthétiques (cible 0.7, leurre 0.3), `line_f1` avec garde-fou est
quasi parfait PAR CONSTRUCTION : à présenter comme une protection d'ingénierie, pas comme une précision
du modèle. La précision réelle se mesure avec les sorties réelles de Chaimae.
