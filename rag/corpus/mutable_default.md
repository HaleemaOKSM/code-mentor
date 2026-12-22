---
title: Argument par défaut mutable
source: Fiche maison
url: https://docs.python.org/3/tutorial/controlflow.html#default-argument-values
---
## Symptôme
Une liste ou un dictionnaire semble garder les valeurs des appels précédents de la fonction. Deux appels indépendants se partagent les mêmes données.

## Cause
La valeur par défaut d'un argument est évaluée une seule fois, à la définition de la fonction, pas à chaque appel. Si elle est mutable (liste, dict, set), tous les appels sans argument utilisent le même objet.

## Exemple fautif et correction
Fautif : def ajouter(x, items=[]): items.append(x); return items
Correct : def ajouter(x, items=None): if items is None: items = []; items.append(x); return items

## Comment le vérifier
Appeler la fonction deux fois de suite sans passer l'argument : le second appel ne doit pas contenir la valeur du premier.
