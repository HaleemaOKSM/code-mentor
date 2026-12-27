---
title: TypeError : mauvais type pour une opération
source: Fiche maison
url: https://docs.python.org/3/library/exceptions.html#TypeError
---
## Symptôme
TypeError: can only concatenate str (not "int") to str, ou unsupported operand type(s) for +. Aussi : 'int' object is not iterable, ou object of type 'int' has no len().

## Cause
Une opération reçoit un type qu'elle ne gère pas. Python ne convertit pas automatiquement un nombre en texte. De plus, input() renvoie toujours une chaîne : il faut la convertir avant de calculer.

## Exemple fautif et correction
Fautif : "âge : " + 5. Correct : "âge : " + str(5), ou une f-string f"âge : {5}".
Fautif : n = input("n ? ") puis n + 1. Correct : n = int(input("n ? ")) puis n + 1.
Fautif : len(5). Correct : len("5") ou str(5).

## Comment le vérifier
Afficher type(x) pour chaque variable en cause et tester avec des entrées de types différents.
