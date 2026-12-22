---
title: Mauvaise condition de comparaison
source: Fiche maison
url: https://docs.python.org/3/reference/expressions.html#comparisons
---
## Symptôme
La fonction donne le bon résultat pour la plupart des valeurs mais se trompe exactement sur la valeur limite : un seuil, un âge minimum, la dernière case d'un tableau.

## Cause
Confusion entre < et <= (ou > et >=). Avec <, la borne est exclue ; avec <=, elle est incluse. Inverser les deux change le comportement uniquement aux bornes.

## Exemple fautif et correction
Règle : une note de 10 ou plus est admise.
Fautif : if note > 10: return "admis"
Correct : if note >= 10: return "admis"

## Comment le vérifier
Tester la valeur limite elle-même, la valeur juste en dessous et la valeur juste au dessus (par exemple 9, 10 et 11).
