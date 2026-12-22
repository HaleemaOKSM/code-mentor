---
title: Valeur retournée incorrecte ou return oublié
source: Fiche maison
url: https://docs.python.org/3/tutorial/controlflow.html#defining-functions
---
## Symptôme
La fonction calcule correctement mais l'appelant reçoit None, ou une valeur inattendue : le résultat intermédiaire au lieu du résultat final, ou le return est placé trop tôt dans une boucle.

## Cause
En Python, une fonction sans instruction return renvoie None. Un return placé dans une boucle termine la fonction dès la première itération. Un return mal indenté change ce qui est renvoyé.

## Exemple fautif et correction
Fautif : def somme(l): total = 0; for x in l: total += x (aucun return, le résultat est None)
Correct : def somme(l): total = 0; for x in l: total += x; return total
Fautif : return placé dans le for, qui renvoie après le premier élément. Correct : return en dehors de la boucle.

## Comment le vérifier
Écrire un test qui compare directement la valeur retournée : assert somme([1, 2, 3]) == 6.
