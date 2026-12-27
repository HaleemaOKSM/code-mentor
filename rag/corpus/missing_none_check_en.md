---
title: Missing None check (NoneType errors)
source: Fiche maison
url: https://docs.python.org/3/library/constants.html#None
---
## Symptom
AttributeError: 'NoneType' object has no attribute ..., or TypeError: 'NoneType' object is not subscriptable. A function or a lookup returned nothing and the code used the result anyway.

## Cause
Many functions return None when there is no result: dict.get when the key is missing, re.search when nothing matches, any function without a return statement. Using that value directly, without checking it, raises the error.

## Faulty example and fix
Faulty: name = users.get(user_id).upper()
Correct: user = users.get(user_id); if user is None: return "unknown"; name = user.upper()
Compare with None using is None, not == None.

## How to check
Write a test with an input that matches nothing (missing id, empty string) and check that the function answers cleanly.
