---
title: Fixtures pytest
source: Fiche maison
url: https://docs.pytest.org/en/stable/how-to/fixtures.html
---
## Principe
Une fixture est une fonction décorée par @pytest.fixture qui prépare une donnée ou un état de départ. Un test la reçoit en la déclarant comme argument, par son nom : pytest l'exécute avant le test et fournit sa valeur.

## Exemple
@pytest.fixture
def notes(): return [12, 15, 9]
def test_moyenne(notes): assert moyenne(notes) == 12
Plusieurs tests peuvent partager la même fixture sans répéter la préparation.

## Fixtures intégrées utiles
tmp_path fournit un dossier temporaire propre à chaque test, utile pour tester la lecture et l'écriture de fichiers. capsys capture ce qui est affiché avec print. monkeypatch remplace temporairement une valeur ou une variable d'environnement.
