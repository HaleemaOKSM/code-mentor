---
title: PEP 8, le guide de style Python
source: Fiche maison
url: https://peps.python.org/pep-0008/
---
## Indentation et longueur de ligne
PEP 8 recommande 4 espaces par niveau d'indentation, jamais de tabulations mélangées avec des espaces. Les lignes ne dépassent pas 79 caractères. Deux lignes vides séparent les fonctions de premier niveau.

## Conventions de nommage
Les fonctions et les variables s'écrivent en snake_case (calcul_total, nom_utilisateur). Les classes s'écrivent en CamelCase (CompteBancaire). Les constantes sont en MAJUSCULES (TAUX_MAX). Les noms doivent être explicites : éviter les noms d'une seule lettre sauf pour de petits indices de boucle.

## Espaces et comparaisons
Un espace autour des opérateurs (a + b) et après les virgules, mais pas à l'intérieur des parenthèses. Pour comparer à None on écrit is None. Pour un booléen on écrit if actif: plutôt que if actif == True:.

## Pourquoi respecter le style
Un code lisible se relit et se corrige plus vite. Des outils gratuits (ruff, flake8, pycodestyle) vérifient automatiquement ces règles.
