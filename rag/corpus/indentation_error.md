---
title: IndentationError et blocs mal alignés
source: Fiche maison
url: https://docs.python.org/3/reference/lexical_analysis.html#indentation
---
## Symptôme
IndentationError: expected an indented block, unindent does not match any outer indentation level, ou TabError: inconsistent use of tabs and spaces.

## Cause
En Python, l'indentation délimite les blocs. Après une ligne qui finit par deux-points (if, for, def, while), le bloc doit être décalé. Mélanger tabulations et espaces est interdit. Une erreur plus discrète ne lève aucune exception : une instruction mal alignée sort du bloc de la boucle ou de la fonction et change le comportement.

## Exemple fautif et correction
Fautif : un return aligné avec le for est exécuté après la boucle et non à chaque tour (ou l'inverse). Vérifier l'alignement par rapport au bloc voulu.
Règle : 4 espaces par niveau, jamais de tabulations (PEP 8). Configurer l'éditeur pour convertir la touche Tab en espaces.

## Comment le vérifier
Afficher les espaces dans l'éditeur, lancer ruff ou python -m py_compile fichier.py, et tester le comportement avec plusieurs éléments.
