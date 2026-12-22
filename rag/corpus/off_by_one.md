---
title: Erreur d'indice (off-by-one)
source: Fiche maison
url: https://docs.python.org/3/library/stdtypes.html#ranges
---
## Symptôme
La boucle fait une itération de trop ou de moins. On obtient souvent une IndexError: list index out of range à la dernière itération, ou le dernier élément n'est jamais traité.

## Cause
range(n) produit les entiers de 0 à n-1 : la borne de fin est exclue. Une liste de n éléments a des indices de 0 à n-1. Écrire range(n + 1) ou range(1, n) décale la boucle d'un cran.

## Exemple fautif et correction
Fautif : for i in range(len(liste) + 1): total += liste[i]
Correct : for i in range(len(liste)): total += liste[i]
Mieux encore : for x in liste: total += x, qui évite tout calcul d'indice.

## Comment le vérifier
Tester avec une liste vide, un seul élément et deux éléments : ce sont les cas limites où l'erreur d'indice apparaît.
