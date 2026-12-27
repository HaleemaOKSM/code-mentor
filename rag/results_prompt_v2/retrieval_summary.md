# Évaluation de la recherche

Embedder : intfloat/multilingual-e5-small · 40 fiches, 155 chunks

Réglage (dev) : {'rrf_k': 10, 'candidates': 20}

## Jeu de test (n=73), moyenne [IC95 %]

| Système | hit@1 | hit@3 | hit@5 | mrr | ndcg@5 | recall@5 |
|---|---|---|---|---|---|---|
| BM25 (lexical) | 0.67 [0.56–0.78] | 0.81 [0.71–0.89] | 0.85 [0.77–0.93] | 0.74 [0.65–0.83] | 0.71 [0.63–0.79] | 0.78 [0.70–0.87] |
| Dense (embeddings) | 0.73 [0.62–0.82] | 0.84 [0.74–0.92] | 0.90 [0.84–0.96] | 0.79 [0.71–0.87] | 0.76 [0.68–0.83] | 0.82 [0.74–0.89] |
| Hybride (RRF) | 0.70 [0.59–0.79] | 0.89 [0.82–0.96] | 0.95 [0.89–0.99] | 0.79 [0.72–0.87] | 0.78 [0.71–0.84] | 0.88 [0.81–0.94] |

## Détection hors sujet
AUC = 0.992, seuil conseillé = 0.825 (J de Youden = 0.97)
