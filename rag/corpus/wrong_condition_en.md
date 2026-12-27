---
title: Wrong comparison and boundary value
source: Fiche maison
url: https://docs.python.org/3/reference/expressions.html#comparisons
---
## Symptom
The function is right for most inputs but wrong exactly on the boundary value: a minimum age, a passing grade, the last cell of an array.

## Cause
Confusing < with <= (or > with >=). With <, the boundary is excluded; with <=, it is included. Swapping them only changes the result at the boundary.

## Faulty example and fix
Rule: a person aged 18 or more can vote.
Faulty: return age > 18. Correct: return age >= 18.

## How to check
Test the boundary itself, the value just below and the value just above (for example 17, 18 and 19).
