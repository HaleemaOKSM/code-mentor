---
title: Boucle while et compteur décalé
source: Fiche maison
url: https://docs.python.org/3/reference/compound_stmts.html#the-while-statement
---
## Symptôme
Une boucle while s'exécute une fois de trop ou une fois de moins. À la fin, le compteur vaut n + 1 au lieu de n, ou le dernier élément n'est jamais traité.

## Cause
Le test de la condition est faux d'une unité : i <= n au lieu de i < n, un compteur initialisé à 1 au lieu de 0, ou un incrément placé avant l'utilisation de la valeur au lieu d'après. Avec i commençant à 0, while i < n s'exécute exactement n fois.

## Exemple fautif et correction
Fautif : i = 0 puis while i <= 3: i += 1 s'exécute 4 fois (i vaut 0, 1, 2, 3).
Correct : while i < 3: i += 1 s'exécute 3 fois.
Pour parcourir une liste, préférer for x in liste, qui évite ce risque.

## Comment le vérifier
Compter les itérations avec n = 0, 1 et 2 et comparer au nombre attendu.
