---
title: Mutable default arguments
source: Fiche maison
url: https://docs.python.org/3/faq/programming.html#why-are-default-values-shared-between-objects
---
## Symptom
A list or dictionary seems to remember values from previous calls. Two independent calls share the same data.

## Cause
A default value is evaluated once, when the function is defined, not at each call. If it is mutable (list, dict, set), every call that omits the argument uses the same object.

## Faulty example and fix
Faulty: def add_tag(tag, tags=[]): tags.append(tag); return tags
Correct: def add_tag(tag, tags=None): if tags is None: tags = []; tags.append(tag); return tags

## How to check
Call the function twice in a row without the argument: the second result must not contain the first value.
