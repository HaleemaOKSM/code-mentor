# Évaluation de la recherche

Embedder : intfloat/multilingual-e5-small · 11 fiches, 44 chunks

Réglage (dev) : {'rrf_k': 60, 'candidates': 20}

## Jeu de test (n=27), moyenne [IC95 %]

| Système | hit@1 | hit@3 | hit@5 | mrr | ndcg@5 | recall@5 |
|---|---|---|---|---|---|---|
| BM25 (lexical) | 0.74 [0.59–0.89] | 0.78 [0.63–0.93] | 0.85 [0.70–0.96] | 0.77 [0.63–0.91] | 0.79 [0.65–0.92] | 0.85 [0.70–0.96] |
| Dense (embeddings) | 0.89 [0.78–1.00] | 0.96 [0.89–1.00] | 1.00 [1.00–1.00] | 0.94 [0.85–1.00] | 0.95 [0.89–1.00] | 0.99 [0.96–1.00] |
| Hybride (RRF) | 0.81 [0.67–0.93] | 0.96 [0.89–1.00] | 1.00 [1.00–1.00] | 0.88 [0.78–0.96] | 0.91 [0.83–0.97] | 0.99 [0.96–1.00] |

## Détection hors sujet
AUC = 0.992, seuil conseillé = 0.812 (J de Youden = 0.95)
