---
title: Off-by-one errors and IndexError
source: Fiche maison
url: https://docs.python.org/3/library/stdtypes.html#ranges
---
## Symptom
The loop runs one time too many or too few. An IndexError: list index out of range appears on the last iteration, or the last element is never processed.

## Cause
range(n) produces 0 to n-1: the end value is excluded. A list with n items has valid indexes 0 to n-1. Writing range(n + 1), range(1, n) or items[n] shifts the loop or the index by one.

## Faulty example and fix
Faulty: for i in range(len(items) + 1): total += items[i]
Correct: for i in range(len(items)): total += items[i]
Better: for x in items: total += x, which avoids any index arithmetic. Use enumerate(items) when you need both the index and the value.

## How to check
Test with an empty list, a one-item list and a two-item list: these edge cases expose off-by-one errors.
