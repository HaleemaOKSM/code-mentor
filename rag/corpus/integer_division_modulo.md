---
title: Division, division entière et modulo
source: Fiche maison
url: https://docs.python.org/3/library/stdtypes.html#numeric-types-int-float-complex
---
## Symptôme
Le résultat est un flottant inattendu (4 / 2 vaut 2.0) ou il est arrondi vers le bas de façon surprenante (7 // 2 vaut 3, et -7 // 2 vaut -4).

## Cause
Le symbole / fait toujours une division réelle et renvoie un flottant. Le symbole // fait une division entière, arrondie vers moins l'infini. Le symbole % donne le reste. On a toujours a == (a // b) * b + a % b.

## Exemple fautif et correction
Fautif : nombre_de_pages = total / par_page renvoie un flottant, par exemple 2.5.
Correct pour compter des pages entières avec un reste : (total + par_page - 1) // par_page.
Fautif : utiliser / pour tester la parité. Correct : n % 2 == 0.

## Comment le vérifier
Tester un multiple exact (6 pour 3), un cas avec reste (7 pour 3) et un nombre négatif.
