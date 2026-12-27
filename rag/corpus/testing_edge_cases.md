---
title: Quels cas limites tester
source: Fiche maison
url: https://docs.pytest.org/en/stable/getting-started.html
---
## Principe
Les bugs se cachent aux frontières. Un bon jeu de tests couvre le cas normal, puis les cas limites : liste vide, un seul élément, deux éléments, zéro, valeur négative, valeur exactement égale à la borne, None, très grande valeur, doublons, type inattendu.

## Quel test révèle quel bug
Erreur d'indice (off-by-one) : tester avec 1 puis 2 éléments.
Mauvaise condition : tester la valeur frontière elle-même, celle juste en dessous et celle juste au dessus.
Argument par défaut mutable : appeler la fonction deux fois de suite sans argument.
Vérification de None oubliée : fournir une entrée qui ne donne aucun résultat.
Return oublié ou erroné : comparer la valeur renvoyée avec assert, pas la sortie console.
Mauvais opérateur : calculer à la main un petit exemple et l'utiliser comme valeur attendue.

## Règle
Un test qui échoue prouve un bug. Un test qui réussit ne prouve que les cas testés.
