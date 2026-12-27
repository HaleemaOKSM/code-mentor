---
title: try et except : bonnes pratiques
source: Fiche maison
url: https://docs.python.org/3/tutorial/errors.html#handling-exceptions
---
## Principe
Le bloc try contient le code qui peut échouer ; except attrape un type d'erreur précis ; else s'exécute si aucune erreur ne s'est produite ; finally s'exécute toujours (fermeture de fichier, par exemple).

## Ce qu'il faut éviter
Un except: nu, ou un except Exception: pass, cache toutes les erreurs, y compris les vraies fautes de programmation, et rend le débogage très difficile. Attraper trop large masque aussi KeyboardInterrupt dans le cas du except nu.

## Exemple fautif et correction
Fautif : try: n = int(texte) except: n = 0.
Correct : try: n = int(texte) except ValueError: n = 0.
Pour signaler une erreur, lever une exception explicite : raise ValueError("âge négatif").

## Comment le vérifier
Tester qu'une fonction lève bien l'exception attendue avec pytest.raises(ValueError), et qu'elle ne l'attrape pas à tort.
