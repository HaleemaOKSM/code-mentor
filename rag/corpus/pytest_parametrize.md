---
title: Plusieurs cas de test avec parametrize
source: Fiche maison
url: https://docs.pytest.org/en/stable/how-to/parametrize.html
---
## Principe
Le décorateur @pytest.mark.parametrize exécute la même fonction de test avec plusieurs jeux de valeurs. Chaque jeu devient un test distinct dans le rapport, ce qui montre précisément quel cas échoue.

## Exemple
@pytest.mark.parametrize("entree, attendu", [([1, 2, 3], 6), ([], 0), ([5], 5)])
def test_somme(entree, attendu): assert somme(entree) == attendu
Le nom de fonction doit commencer par test_ et les noms de paramètres doivent correspondre aux arguments de la fonction.

## Intérêt pour les bugs
Les cas limites (liste vide, un élément, valeur frontière) se testent sans copier le code. Un cas qui échoue apparaît avec ses valeurs, par exemple test_somme[entree1-0].
