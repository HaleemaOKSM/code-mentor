---
title: Wrong arithmetic operator
source: Fiche maison
url: https://docs.python.org/3/reference/expressions.html#binary-arithmetic-operations
---
## Symptom
The program runs without any error but the result is wrong: a total that is too small, a negative sign, an absurd average. No exception is raised, so the bug is easy to miss.

## Cause
One operator was replaced by another: - instead of +, * instead of /, == instead of !=. Python executes exactly what is written.

## Faulty example and fix
Faulty: average = total * len(grades). Correct: average = total / len(grades).
Faulty: total -= price inside a loop that should add prices. Correct: total += price.

## How to check
Compute a small example by hand (grades 2, 4, 6 give an average of 4) and write a pytest test that asserts this expected value.
