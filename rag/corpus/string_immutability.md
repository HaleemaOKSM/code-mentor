---
title: Les chaînes de caractères sont immuables
source: Fiche maison
url: https://docs.python.org/3/library/stdtypes.html#text-sequence-type-str
---
## Symptôme
TypeError: 'str' object does not support item assignment quand on écrit s[0] = "A". Ou bien s.upper() ne semble rien changer.

## Cause
Une chaîne ne peut pas être modifiée sur place. Toutes les méthodes de chaîne (upper, replace, strip) renvoient une nouvelle chaîne et laissent l'original intact. Si on ne récupère pas le résultat, il est perdu.

## Exemple fautif et correction
Fautif : s = "salut" puis s.upper() sans affecter ; s reste "salut". Correct : s = s.upper().
Fautif : s[0] = "S". Correct : s = "S" + s[1:], ou s.replace("s", "S", 1).
Pour de nombreuses modifications, passer par une liste de caractères puis "".join(liste).

## Comment le vérifier
Comparer la valeur de la variable avant et après l'appel dans un test.
