---
title: Dictionnaire, ensemble ou attribut de classe partagé
source: Fiche maison
url: https://docs.python.org/3/faq/programming.html#why-are-default-values-shared-between-objects
---
## Symptôme
Un dictionnaire ou un ensemble garde les entrées des appels précédents. Ou bien tous les objets d'une classe partagent la même liste.

## Cause
Le mécanisme est le même que pour les listes par défaut : la valeur par défaut est créée une seule fois, à la définition de la fonction. Un attribut de classe mutable (items = [] écrit directement dans la classe) est partagé par toutes les instances.

## Exemple fautif et correction
Fautif : def enregistrer(nom, registre={}): registre[nom] = True; return registre.
Correct : def enregistrer(nom, registre=None): if registre is None: registre = {} puis on remplit registre.
Pour une classe, créer la liste dans __init__ : self.items = [] au lieu de la déclarer dans le corps de la classe.

## Comment le vérifier
Appeler la fonction deux fois de suite sans argument, ou créer deux instances, et vérifier que les données ne sont pas partagées.
