---
title: Confusion entre = et ==
source: Fiche maison
url: https://docs.python.org/3/reference/simple_stmts.html#assignment-statements
---
## Symptôme
if x = 3: provoque une SyntaxError: invalid syntax. À l'inverse, une ligne x == 5 écrite seule ne fait rien et x ne change pas.

## Cause
Le symbole = affecte une valeur à une variable ; == compare deux valeurs et renvoie un booléen. Une comparaison utilisée comme instruction calcule un booléen puis l'ignore. L'opérateur := (morse) permet d'affecter à l'intérieur d'une expression.

## Exemple fautif et correction
Fautif : if x = 3: print("trois").
Correct : if x == 3: print("trois").
Fautif : x == 5 quand on voulait changer x. Correct : x = 5.

## Comment le vérifier
Les outils d'analyse statique (ruff, pylint) signalent une comparaison sans effet. Un test qui vérifie la valeur de x après l'appel révèle aussi l'erreur.
