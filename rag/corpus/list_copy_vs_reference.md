---
title: Copie de liste ou simple référence
source: Fiche maison
url: https://docs.python.org/3/library/copy.html
---
## Symptôme
Modifier une liste modifie aussi une autre liste. Une grille créée avec [[0] * 3] * 3 voit toutes ses lignes changer en même temps.

## Cause
b = a ne copie rien : a et b sont deux noms pour le même objet. Une copie superficielle s'obtient avec a.copy(), a[:] ou list(a), mais les listes imbriquées restent partagées. Pour une copie complète, utiliser copy.deepcopy. L'expression [[0] * 3] * 3 répète trois fois la même ligne.

## Exemple fautif et correction
Fautif : grille = [[0] * 3] * 3 puis grille[0][0] = 1 modifie les trois lignes.
Correct : grille = [[0] * 3 for _ in range(3)].
Fautif : b = a puis b.append(4) modifie a. Correct : b = a.copy().

## Comment le vérifier
Modifier la copie puis vérifier que l'original n'a pas changé, avec assert a == [1, 2, 3].
