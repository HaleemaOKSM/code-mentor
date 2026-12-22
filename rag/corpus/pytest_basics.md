---
title: Écrire et lancer des tests avec pytest
source: Fiche maison
url: https://docs.pytest.org/en/stable/getting-started.html
---
## Principe
pytest découvre les fichiers nommés test_*.py et exécute les fonctions dont le nom commence par test_. Un test réussit si aucune assertion n'échoue.

## Exemple
Fichier test_solution.py : from solution import somme; def test_somme(): assert somme([1, 2, 3]) == 6
Lancer : python -m pytest -q

## Lire un échec
Quand assert échoue, pytest affiche la ligne du test, la valeur obtenue et la valeur attendue. Le résumé final indique le nombre de tests réussis et échoués. Le code de sortie est 0 si tout passe, 1 si au moins un test échoue.

## Bons réflexes
Tester un cas normal, un cas limite (liste vide, valeur frontière) et un cas d'erreur. Un test échoué prouve un bug ; un test réussi ne prouve que les cas testés.
