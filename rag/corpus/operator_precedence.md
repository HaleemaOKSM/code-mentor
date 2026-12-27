---
title: Priorité des opérateurs
source: Fiche maison
url: https://docs.python.org/3/reference/expressions.html#operator-precedence
---
## Symptôme
Le résultat est faux sans aucune erreur. Exemple : la moyenne a + b / 2 ne donne pas la moyenne de a et b.

## Cause
Python applique les priorités mathématiques : la puissance **, puis * / // %, puis + -, puis les comparaisons, puis not, and, or. Donc a + b / 2 se lit a + (b / 2). Autre piège : -2 ** 2 vaut -4, car la puissance passe avant le signe moins.

## Exemple fautif et correction
Fautif : moyenne = a + b / 2. Correct : moyenne = (a + b) / 2.
Fautif : -2 ** 2 quand on voulait 4. Correct : (-2) ** 2.
Dans le doute, ajouter des parenthèses : elles ne coûtent rien et clarifient l'intention.

## Comment le vérifier
Calculer à la main un petit exemple (a = 2, b = 4 doit donner 3) et le mettre dans un test.
