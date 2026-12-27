---
title: print n'est pas return
source: Fiche maison
url: https://docs.python.org/3/tutorial/controlflow.html#defining-functions
---
## Symptôme
La fonction affiche le bon résultat à l'écran, mais l'appelant reçoit None et un test comme assert double(2) == 4 échoue.

## Cause
print envoie du texte à la console ; il ne produit aucune valeur utilisable par le reste du programme. Seul return renvoie une valeur à l'appelant. Une fonction qui se termine sans return renvoie None.

## Exemple fautif et correction
Fautif : def double(x): print(x * 2). L'appel y = double(2) donne y égal à None.
Correct : def double(x): return x * 2.
Garder print pour l'affichage final, jamais pour transmettre un résultat.

## Comment le vérifier
Dans le test, comparer la valeur renvoyée avec l'attendu : assert double(2) == 4. Un test ne lit pas la console.
