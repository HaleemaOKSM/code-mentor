---
title: Comparer des nombres à virgule flottante
source: Fiche maison
url: https://docs.python.org/3/tutorial/floatingpoint.html
---
## Symptôme
0.1 + 0.2 == 0.3 renvoie False. Une condition d'égalité sur un résultat de calcul décimal échoue sans raison apparente.

## Cause
Les flottants sont stockés en binaire et la plupart des décimaux n'ont pas de représentation exacte : 0.1 + 0.2 vaut 0.30000000000000004. Comparer deux flottants avec == est donc fragile.

## Exemple fautif et correction
Fautif : if total == 0.3.
Correct : if math.isclose(total, 0.3) ou abs(total - 0.3) < 1e-9.
Pour de l'argent, utiliser decimal.Decimal ou des entiers (centimes) plutôt que des flottants.

## Comment le vérifier
Dans un test pytest, comparer avec pytest.approx : assert total == pytest.approx(0.3).
