import unittest

from prefix_cache.tokens import prefix_length, tokenize


class TokenizeTest(unittest.TestCase):
    def test_case_is_folded(self):
        self.assertEqual(tokenize("Hello World"), ["hello", "world"])

    def test_punctuation_is_dropped(self):
        self.assertEqual(tokenize("refunds, shipping; warranty!"), ["refunds", "shipping", "warranty"])

    def test_an_empty_prompt_has_no_tokens(self):
        self.assertEqual(tokenize("   "), [])

    def test_hyphenated_words_stay_one_token(self):
        self.assertEqual(tokenize("mm-hmm"), ["mm-hmm"])


class PrefixLengthTest(unittest.TestCase):
    def test_shared_opening_counts(self):
        self.assertEqual(prefix_length(["a", "b", "c"], ["a", "b", "d"]), 2)

    def test_no_shared_opening(self):
        self.assertEqual(prefix_length(["a"], ["b"]), 0)

    def test_a_shorter_sequence_can_be_a_prefix(self):
        self.assertEqual(prefix_length(["a", "b"], ["a", "b", "c"]), 2)

    def test_two_empty_sequences_share_nothing(self):
        self.assertEqual(prefix_length([], []), 0)


if __name__ == "__main__":
    unittest.main()
