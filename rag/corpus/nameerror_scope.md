---
title: NameError et portée des variables
source: Fiche maison
url: https://docs.python.org/3/tutorial/classes.html#python-scopes-and-namespaces
---
## Symptôme
NameError: name 'x' is not defined, ou UnboundLocalError: cannot access local variable 'compteur' where it is not associated with a value.

## Cause
NameError : la variable n'existe pas à cet endroit, à cause d'une faute de frappe ou parce qu'elle est définie dans une autre fonction. UnboundLocalError : dans une fonction, toute affectation (par exemple compteur += 1) rend la variable locale ; Python ne va plus lire la variable globale du même nom.

## Exemple fautif et correction
Fautif : compteur = 0 puis def inc(): compteur += 1 lève UnboundLocalError.
Correct : def inc(c): return c + 1 et compteur = inc(compteur). Le mot-clé global fonctionne mais complique le code ; à éviter.

## Comment le vérifier
Appeler la fonction deux fois et vérifier que le résultat dépend bien des arguments, pas d'un état caché.
