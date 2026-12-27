---
title: Docstrings et commentaires
source: Fiche maison
url: https://peps.python.org/pep-0257/
---
## Docstring
Une docstring est une chaîne entre triples guillemets placée juste après la ligne def ou class. La première ligne est un résumé court à l'impératif ou au présent. On peut ensuite décrire les arguments, la valeur retournée et les exceptions levées. Elle est accessible avec help(fonction).

## Commentaires
Un commentaire commence par # et explique pourquoi on fait quelque chose, pas ce que fait la ligne, qui se lit déjà dans le code. Commenter chaque ligne alourdit le code ; un commentaire devenu faux est pire que pas de commentaire.

## Exemple
def moyenne(notes): """Renvoie la moyenne des notes ; lève ValueError si la liste est vide."""
Documenter les cas limites (liste vide) aide aussi à écrire les tests correspondants.
