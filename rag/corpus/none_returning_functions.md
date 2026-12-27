---
title: Fonctions qui renvoient None sans qu'on s'y attende
source: Fiche maison
url: https://docs.python.org/3/library/stdtypes.html#mutable-sequence-types
---
## Symptôme
TypeError: 'NoneType' object is not subscriptable ou AttributeError: 'NoneType' object has no attribute. La variable contient None alors qu'on attendait une liste, une chaîne ou un objet.

## Cause
Plusieurs fonctions courantes renvoient None : dict.get(cle) quand la clé est absente, re.search quand rien ne correspond, et les méthodes qui modifient en place comme list.sort(), list.append() ou list.reverse(). Écrire liste = liste.sort() remplace la liste par None.

## Exemple fautif et correction
Fautif : triee = l.sort() puis triee[0] provoque une TypeError.
Correct : triee = sorted(l), ou l.sort() sans réaffecter le résultat.
Fautif : re.search(motif, texte).group(0) plante si rien ne correspond. Correct : tester d'abord si le résultat est None.

## Comment le vérifier
Tester avec une entrée qui ne donne aucun résultat : texte sans correspondance, clé absente.
