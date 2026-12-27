---
title: Déboguer avec print, assert et pdb
source: Fiche maison
url: https://docs.python.org/3/library/pdb.html
---
## Afficher et vérifier
Afficher la valeur des variables avec print ou une f-string f"{x=}" aide à voir où le programme s'écarte de ce qu'on attend. L'instruction assert condition, "message" arrête le programme si une hypothèse est fausse.

## Déboguer pas à pas avec pdb
Écrire breakpoint() dans le code arrête l'exécution et ouvre le débogueur pdb. Commandes principales : n (ligne suivante), s (entrer dans la fonction), c (continuer), p variable (afficher), l (voir le code autour), q (quitter). On peut aussi lancer un script avec python -m pdb script.py.

## Méthode
Reproduire l'erreur avec la plus petite entrée, lire la dernière ligne du traceback, poser un point d'arrêt juste avant la ligne en cause, puis comparer les valeurs réelles aux valeurs attendues.
