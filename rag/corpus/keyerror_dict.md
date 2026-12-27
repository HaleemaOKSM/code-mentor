---
title: KeyError : clé absente d'un dictionnaire
source: Fiche maison
url: https://docs.python.org/3/library/stdtypes.html#mapping-types-dict
---
## Symptôme
KeyError: 'sara' apparaît quand on lit une clé qui n'existe pas dans un dictionnaire.

## Cause
d[cle] lève une KeyError si la clé est absente. Il existe plusieurs façons de lire une clé facultative : d.get(cle, valeur_par_defaut), le test cle in d, un collections.defaultdict, ou un try/except KeyError. Attention : d.get(cle) sans second argument renvoie None, qui peut provoquer l'erreur suivante.

## Exemple fautif et correction
Avec ages = {"ali": 20} : ages["sara"] lève KeyError.
Correct : ages.get("sara", 0) renvoie 0.
Pour compter des occurrences : compteur = {} puis compteur[mot] = compteur.get(mot, 0) + 1.

## Comment le vérifier
Tester avec une clé présente, une clé absente et un dictionnaire vide.
