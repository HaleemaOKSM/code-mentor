---
title: Tranches de liste et indices négatifs
source: Fiche maison
url: https://docs.python.org/3/tutorial/introduction.html#lists
---
## Symptôme
Une tranche renvoie un élément de trop ou de moins, ou le dernier élément manque. Autre cas : liste[len(liste)] provoque une IndexError alors qu'une tranche hors limites ne lève jamais d'erreur.

## Cause
Dans liste[a:b], l'indice a est inclus et b est exclu, comme pour range. Un indice négatif compte depuis la fin : liste[-1] est le dernier élément et liste[:-1] contient tous les éléments sauf le dernier. Les indices valides d'une liste de n éléments vont de 0 à n-1 (ou de -n à -1).

## Exemple fautif et correction
Avec l = [10, 20, 30, 40], l[1:3] vaut [20, 30] et l[-1] vaut 40.
Fautif : prendre les trois premiers avec l[0:2], qui n'en donne que deux. Correct : l[0:3] ou l[:3].
Fautif : l[len(l)] lève IndexError. Correct : l[len(l) - 1] ou l[-1].

## Comment le vérifier
Pour une tranche dans les limites, len(l[a:b]) doit valoir b - a. Tester avec une liste vide et une liste d'un seul élément.
