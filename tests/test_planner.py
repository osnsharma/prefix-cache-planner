import itertools
import unittest

from prefix_cache.cache import Request, run
from prefix_cache.planner import (
    best_order,
    compare_orders,
    greedy_order,
    input_order,
    lexicographic_order,
)
from prefix_cache.tokens import tokenize

SYSTEM = tuple(tokenize("you are a support assistant answer from the context below"))
A = tuple(tokenize("returns are free within thirty days"))
B = tuple(tokenize("shipping is free over fifty and takes three days"))
C = tuple(tokenize("warranty covers manufacturing faults for two years"))


def req(rid, *parts):
    tokens = []
    for part in parts:
        tokens.extend(part)
    return Request(rid, tuple(tokens))


REQUESTS = [
    req("r1", SYSTEM, A),
    req("r2", SYSTEM, B),
    req("r3", SYSTEM, A),
    req("r4", SYSTEM, C),
    req("r5", SYSTEM, B),
]


class OrderTest(unittest.TestCase):
    def test_input_order_is_untouched(self):
        self.assertEqual([r.id for r in input_order(REQUESTS)], ["r1", "r2", "r3", "r4", "r5"])

    def test_lexicographic_order_sorts_by_tokens(self):
        ordered = lexicographic_order(REQUESTS)
        self.assertEqual([r.tokens for r in ordered], sorted(r.tokens for r in REQUESTS))

    def test_lexicographic_order_keeps_a_shared_prefix_together(self):
        ordered = lexicographic_order(REQUESTS)
        positions = [i for i, r in enumerate(ordered) if r.tokens[len(SYSTEM):] == A]
        self.assertEqual(positions, [0, 1])

    def test_greedy_starts_from_the_smallest_token_sequence(self):
        ordered = greedy_order(REQUESTS)
        self.assertEqual(ordered[0].tokens, min(r.tokens for r in REQUESTS))

    def test_greedy_keeps_every_request_once(self):
        self.assertEqual(sorted(r.id for r in greedy_order(REQUESTS)), sorted(r.id for r in REQUESTS))

    def test_ordering_does_not_lose_requests(self):
        for order in (input_order, lexicographic_order, greedy_order):
            self.assertEqual(len(order(REQUESTS)), len(REQUESTS))


class CostTest(unittest.TestCase):
    def test_grouping_a_shared_prefix_beats_interleaving(self):
        interleaved = run([REQUESTS[0], REQUESTS[1], REQUESTS[2], REQUESTS[3], REQUESTS[4]], 40)
        grouped = run(lexicographic_order(REQUESTS), 40)
        self.assertLessEqual(grouped.cost, interleaved.cost)

    def test_a_bigger_cache_never_costs_more(self):
        small = run(REQUESTS, 40).cost
        large = run(REQUESTS, 400).cost
        self.assertLessEqual(large, small + 1e-12)

    def test_the_same_run_twice_costs_the_same(self):
        self.assertEqual(run(REQUESTS, 40).cost, run(REQUESTS, 40).cost)


class BestOrderTest(unittest.TestCase):
    def test_the_best_order_is_no_worse_than_any_other(self):
        best = best_order(REQUESTS, 40)[1].cost
        for candidate in itertools.permutations(REQUESTS):
            self.assertLessEqual(best, run(list(candidate), 40).cost + 1e-12)

    def test_too_many_requests_for_an_exact_search_is_refused(self):
        many = [req("x%d" % i, SYSTEM, A) for i in range(8)]
        with self.assertRaises(ValueError):
            best_order(many, 40)

    def test_the_best_order_contains_every_request(self):
        order, _simulation = best_order(REQUESTS, 40)
        self.assertEqual(sorted(r.id for r in order), sorted(r.id for r in REQUESTS))


class CompareTest(unittest.TestCase):
    def test_three_orderings_are_compared_by_default(self):
        labels = [label for label, _sim in compare_orders(REQUESTS, 40)]
        self.assertEqual(labels, ["input order", "lexicographic", "greedy chain"])

    def test_exact_adds_a_fourth_row(self):
        self.assertEqual(len(compare_orders(REQUESTS, 40, exact=True)), 4)


if __name__ == "__main__":
    unittest.main()
