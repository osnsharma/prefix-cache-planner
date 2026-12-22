"""Orderings of the same requests, and what each one costs.

The requests do not change; only the order they arrive in does. Because the
cache is a tree with a budget, putting requests that share a prefix next to
each other keeps that prefix hot, and putting an unrelated request between them
can push it out. So the order is a cost decision, and it can be measured.
"""

import itertools

from .cache import run
from .tokens import prefix_length


def input_order(requests):
    """Whatever order the requests arrived in."""
    return list(requests)


def lexicographic_order(requests):
    """Sort by the token sequence itself.

    Requests that share a prefix share a beginning, so sorting groups them next
    to each other for free: no scoring, no lookahead, one pass.
    """
    return sorted(requests, key=lambda request: request.tokens)


def greedy_order(requests):
    """Chain each request to the one it shares the most prefix with."""
    remaining = sorted(requests, key=lambda request: request.tokens)
    if not remaining:
        return []
    ordered = [remaining.pop(0)]
    while remaining:
        last = ordered[-1].tokens
        best = max(
            remaining,
            key=lambda request: (prefix_length(last, request.tokens), [-ord(c) for c in "".join(request.tokens)]),
        )
        remaining.remove(best)
        ordered.append(best)
    return ordered


def best_order(requests, capacity, limit=7, **prices):
    """The cheapest ordering, by trying all of them. Small inputs only.

    This exists to check the cheap heuristics rather than to run in production:
    factorial growth means it is useful up to about seven requests.
    """
    if len(requests) > limit:
        raise ValueError("exact search is limited to %d requests" % limit)
    best = None
    for candidate in itertools.permutations(requests):
        simulation = run(list(candidate), capacity, **prices)
        if best is None or simulation.cost < best[1].cost - 1e-12:
            best = (list(candidate), simulation)
    return best


def compare_orders(requests, capacity, exact=False, **prices):
    """Every ordering this module offers, cheapest last. Returns [(label, sim)]."""
    results = [
        ("input order", run(input_order(requests), capacity, **prices)),
        ("lexicographic", run(lexicographic_order(requests), capacity, **prices)),
        ("greedy chain", run(greedy_order(requests), capacity, **prices)),
    ]
    if exact:
        order, simulation = best_order(requests, capacity, **prices)
        results.append(("best of all orders", simulation))
    return results
