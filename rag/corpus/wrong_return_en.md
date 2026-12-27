---
title: Missing or wrong return value
source: Fiche maison
url: https://docs.python.org/3/tutorial/controlflow.html#defining-functions
---
## Symptom
The function computes correctly but the caller receives None, or the wrong value: an intermediate result instead of the final one, or a return placed too early inside a loop.

## Cause
A function without a return statement returns None. A return inside a loop ends the function at the first iteration. A badly indented return changes what is returned and when.

## Faulty example and fix
Faulty: def total(items): s = 0; for x in items: s += x (no return, so the result is None).
Correct: def total(items): s = 0; for x in items: s += x; return s
Faulty: a return inside the for loop returns after the first item. Correct: put the return after the loop.

## How to check
Compare the returned value directly: assert total([1, 2, 3]) == 6.
