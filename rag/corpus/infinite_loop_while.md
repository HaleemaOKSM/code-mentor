---
title: Boucle infinie
source: Fiche maison
url: https://docs.python.org/3/reference/compound_stmts.html#the-while-statement
---
## Symptôme
Le programme ne s'arrête jamais, le processeur est occupé et rien ne s'affiche à la fin. On l'interrompt avec Ctrl+C.

## Cause
La condition du while ne devient jamais fausse : oubli de l'incrément (i += 1), variable de la condition jamais modifiée dans la boucle, condition mal écrite, ou while True sans instruction break atteignable.

## Exemple fautif et correction
Fautif : i = 0 puis while i < 5: print(i), sans jamais modifier i.
Correct : ajouter i += 1 dans la boucle, ou utiliser for i in range(5).
Pour les tests, toujours prévoir un délai maximal (timeout) : un test qui boucle à l'infini bloque tout le reste.

## Comment le vérifier
Exécuter avec un petit n et vérifier que la boucle se termine, puis utiliser un timeout dans la configuration de test.
