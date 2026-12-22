---
title: Vérification de None oubliée
source: Fiche maison
url: https://docs.python.org/3/library/constants.html#None
---
## Symptôme
Le programme plante avec AttributeError: 'NoneType' object has no attribute ... ou TypeError: 'NoneType' object is not subscriptable. Cela arrive quand une fonction ou une recherche ne trouve rien.

## Cause
Beaucoup de fonctions renvoient None quand il n'y a pas de résultat (dict.get, re.match, une fonction sans return). Utiliser ce résultat directement sans le tester provoque l'erreur.

## Exemple fautif et correction
Fautif : nom = utilisateurs.get(id).upper()
Correct : u = utilisateurs.get(id); if u is None: return "inconnu"; nom = u.upper()
On compare à None avec is None, pas avec == None.

## Comment le vérifier
Écrire un test avec une entrée qui ne correspond à rien (identifiant absent, chaîne vide) et vérifier que la fonction répond proprement.
