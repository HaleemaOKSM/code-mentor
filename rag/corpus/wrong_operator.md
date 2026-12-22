---
title: Mauvais opérateur arithmétique
source: Fiche maison
url: https://docs.python.org/3/reference/expressions.html#binary-arithmetic-operations
---
## Symptôme
Le programme s'exécute sans erreur mais le résultat est faux : total trop petit, moyenne absurde, signe inversé. Aucune exception n'est levée, ce qui rend le bug difficile à voir.

## Cause
Un opérateur a été remplacé par un autre : - au lieu de +, * au lieu de /, == au lieu de !=. Python exécute l'expression telle qu'elle est écrite.

## Exemple fautif et correction
Fautif : moyenne = somme * len(notes)
Correct : moyenne = somme / len(notes)
Fautif : total = total - prix
Correct : total = total + prix

## Comment le vérifier
Calculer à la main un petit exemple (par exemple [2, 4, 6] doit donner une moyenne de 4) et écrire un test pytest avec cette valeur attendue.
