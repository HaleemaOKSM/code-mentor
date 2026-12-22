---
title: Lire un traceback Python
source: Fiche maison
url: https://docs.python.org/3/tutorial/errors.html
---
## Structure d'un traceback
Quand une exception n'est pas rattrapée, Python affiche un traceback : la pile des appels, du plus ancien (en haut) au plus récent (en bas). Chaque entrée indique le fichier, le numéro de ligne, la fonction et la ligne de code.

## Par où commencer
Lire de bas en haut. La dernière ligne donne le type de l'erreur et son message (IndexError: list index out of range, TypeError, NameError, AttributeError). Juste au dessus se trouve la ligne exacte qui a levé l'exception, c'est là qu'il faut regarder en premier.

## Types d'erreurs fréquents
IndexError : indice hors de la liste. KeyError : clé absente d'un dictionnaire. TypeError : opération sur un mauvais type, par exemple None. NameError : variable non définie. AttributeError : l'objet n'a pas cet attribut ou cette méthode. SyntaxError : le code est mal écrit et ne peut même pas démarrer.

## Réflexe de débogage
Reproduire l'erreur avec la plus petite entrée possible, lire la dernière ligne, remonter à la ligne indiquée, puis vérifier les valeurs des variables avec print ou un débogueur.
