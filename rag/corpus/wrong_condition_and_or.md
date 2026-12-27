---
title: Conditions avec and, or et not mal combinées
source: Fiche maison
url: https://docs.python.org/3/reference/expressions.html#boolean-operations
---
## Symptôme
Une condition est toujours vraie ou jamais vraie. Exemple : x > 0 or x < 10 est vrai pour tous les nombres, alors qu'on voulait l'intervalle entre 0 et 10.

## Cause
or est vrai dès qu'une seule partie est vraie ; and exige que les deux le soient. Pour un intervalle, il faut and, ou la forme chaînée 0 < x < 10. Par ailleurs, not a and b signifie (not a) and b, et non not (a and b). Les lois de De Morgan donnent not (a and b) équivalent à (not a) or (not b).

## Exemple fautif et correction
Fautif : if x != 1 or x != 2 est toujours vrai, car aucun nombre n'est égal à 1 et à 2 en même temps.
Correct : if x != 1 and x != 2, ou encore if x not in (1, 2).

## Comment le vérifier
Tester une valeur dedans, une valeur dehors et chaque borne. Écrire la table de vérité sur un exemple simple.
