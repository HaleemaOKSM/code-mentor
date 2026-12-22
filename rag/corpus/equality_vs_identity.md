---
title: Égalité (==) et identité (is)
source: Fiche maison
url: https://docs.python.org/3/reference/expressions.html#is-not
---
## Deux questions différentes
== demande « ces deux objets ont-ils la même valeur ? ». is demande « est-ce exactement le même objet en mémoire ? ». Deux listes [1, 2] créées séparément sont égales (==) mais ne sont pas identiques (is).

## Quand utiliser is
On utilise is uniquement pour comparer à None, True ou False : if x is None. None est un objet unique, donc is est correct et rapide. Pour comparer des nombres, des chaînes ou des listes, on utilise toujours ==.

## Piège classique
Écrire if nom is "Alice" peut sembler marcher puis échouer, car l'identité des chaînes dépend de l'implémentation de Python. Il faut écrire if nom == "Alice". Confondre = (affectation) et == (comparaison) est une autre erreur fréquente.

## Comment le vérifier
Tester avec deux objets égaux mais créés séparément : a == b vaut True alors que a is b vaut False.
