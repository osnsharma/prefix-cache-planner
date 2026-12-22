import unittest

from prefix_cache.cache import PrefixCache, Request, run
from prefix_cache.tokens import tokenize

SYSTEM = tokenize("you are a support assistant answer from the context below")
DOC_A = tokenize("returns are free within thirty days and the label is prepaid")
DOC_B = tokenize("shipping is free over fifty and takes three working days")


def request(rid, *parts):
    tokens = []
    for part in parts:
        tokens.extend(part)
    return Request(rid, tuple(tokens))


class LongestPrefixTest(unittest.TestCase):
    def test_an_empty_cache_matches_nothing(self):
        self.assertEqual(PrefixCache(10).longest_prefix(SYSTEM), 0)

    def test_an_inserted_prompt_is_fully_matched(self):
        cache = PrefixCache(100)
        cache.insert(SYSTEM)
        self.assertEqual(cache.longest_prefix(SYSTEM), len(SYSTEM))

    def test_a_shared_opening_is_matched_up_to_the_divergence(self):
        cache = PrefixCache(100)
        cache.insert(SYSTEM + DOC_A)
        self.assertEqual(cache.longest_prefix(SYSTEM + DOC_B), len(SYSTEM))

    def test_a_different_opening_matches_nothing(self):
        cache = PrefixCache(100)
        cache.insert(SYSTEM)
        self.assertEqual(cache.longest_prefix(DOC_B), 0)


class EvictionTest(unittest.TestCase):
    def test_capacity_is_never_exceeded(self):
        cache = PrefixCache(10)
        cache.insert(SYSTEM)
        self.assertLessEqual(len(cache), 10)

    def test_evicting_a_prefix_also_drops_everything_below_it(self):
        cache = PrefixCache(100)
        cache.insert(SYSTEM + DOC_A)
        cache._drop(tuple(SYSTEM[:3]))
        # The ancestors of the dropped prefix survive: a prefix tree keeps the
        # shorter matches even when the longer ones below them are gone.
        self.assertEqual(len(cache), 2)
        self.assertEqual(cache.longest_prefix(SYSTEM), 2)

    def test_the_least_recently_used_prefix_goes_first(self):
        cache = PrefixCache(6)
        cache.insert(["a", "b", "c"])       # 3 nodes
        cache.insert(["x", "y", "z"])       # 3 nodes, full
        cache.touch(["a", "b", "c"], 3)  # a request just used them
        cache.insert(["p", "q", "r"])       # must evict x,y,z
        self.assertEqual(cache.longest_prefix(["x", "y", "z"]), 0)
        self.assertEqual(cache.longest_prefix(["a", "b", "c"]), 3)

    def test_eviction_is_counted(self):
        cache = PrefixCache(4)
        cache.insert(["a", "b", "c", "d"])
        cache.insert(["w", "x", "y", "z"])
        self.assertGreater(cache.evictions, 0)

    def test_a_zero_capacity_is_refused(self):
        with self.assertRaises(ValueError):
            PrefixCache(0)


class ServeTest(unittest.TestCase):
    def test_the_first_request_pays_for_every_token(self):
        row = PrefixCache(100).serve(request("r1", SYSTEM))
        self.assertEqual((row["cached_tokens"], row["fresh_tokens"]), (0, len(SYSTEM)))

    def test_the_second_request_with_the_same_opening_pays_for_the_difference(self):
        cache = PrefixCache(100)
        cache.serve(request("r1", SYSTEM, DOC_A))
        row = cache.serve(request("r2", SYSTEM, DOC_B))
        self.assertEqual(row["cached_tokens"], len(SYSTEM))
        self.assertEqual(row["fresh_tokens"], len(DOC_B))

    def test_a_cached_token_is_cheaper_than_a_fresh_one(self):
        cache = PrefixCache(100)
        first = cache.serve(request("r1", SYSTEM))
        second = cache.serve(request("r2", SYSTEM))
        self.assertLess(second["cost"], first["cost"])


class RunTest(unittest.TestCase):
    def test_totals_add_up(self):
        requests = [request("r1", SYSTEM, DOC_A), request("r2", SYSTEM, DOC_B)]
        simulation = run(requests, 100)
        self.assertEqual(simulation.prompt_tokens, sum(len(r.tokens) for r in requests))
        self.assertEqual(
            simulation.cached_tokens + simulation.fresh_tokens, simulation.prompt_tokens
        )

    def test_hit_rate_is_the_share_of_cached_tokens(self):
        simulation = run([request("r1", SYSTEM), request("r2", SYSTEM)], 100)
        self.assertAlmostEqual(simulation.hit_rate, len(SYSTEM) / (2 * len(SYSTEM)))

    def test_an_empty_run_costs_nothing(self):
        simulation = run([], 10)
        self.assertEqual((simulation.prompt_tokens, simulation.cost), (0, 0.0))

    def test_describe_names_the_numbers(self):
        text = run([request("r1", SYSTEM)], 100).describe()
        self.assertIn("1 requests", text)
        self.assertIn("evictions", text)


if __name__ == "__main__":
    unittest.main()
