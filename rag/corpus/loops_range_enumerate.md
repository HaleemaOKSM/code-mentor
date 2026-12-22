---
title: Boucles, range et enumerate
source: Fiche maison
url: https://docs.python.org/3/tutorial/controlflow.html#the-range-function
---
## Ce que génère range
range(5) produit 0, 1, 2, 3, 4 : on part de 0 et la borne de fin est exclue. range(1, 5) produit 1, 2, 3, 4. range(1, 6) produit 1 à 5. range(0, 10, 2) avance de 2 en 2. La longueur de range(a, b) est b - a.

## Parcourir une liste
La forme la plus simple et la plus sûre est de parcourir directement les éléments : for x in liste. Elle évite tout calcul d'indice, donc toute erreur d'indice.

## Avoir l'indice et la valeur
Quand on a besoin des deux, on utilise enumerate : for i, x in enumerate(liste). On peut choisir le point de départ avec enumerate(liste, start=1). C'est plus lisible et plus sûr que range(len(liste)).

## Boucles imbriquées et arrêt
break quitte la boucle, continue passe à l'itération suivante. Parcourir deux listes en parallèle se fait avec zip(a, b).
