"""Turning prompt text into the token sequence the cache is keyed on.

A real tokenizer is model specific and this tool does not need one: the cache
only cares that equal prefixes produce equal keys, so words are enough to show
the effect. Prices are per token either way.
"""

import re

_WORD = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")


def tokenize(text):
    """Lowercased word tokens, punctuation dropped."""
    return _WORD.findall(text.lower())


def prefix_length(left, right):
    """How many leading tokens two sequences share."""
    count = 0
    for a, b in zip(left, right):
        if a != b:
            break
        count += 1
    return count
