import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from prefix_cache.cli import main

REQUESTS = [
    {"id": "r1", "prompt": "you are a support assistant answer from the context below returns are free within thirty days", "max_output": 100},
    {"id": "r2", "prompt": "you are a support assistant answer from the context below shipping is free over fifty", "max_output": 100},
    {"id": "r3", "prompt": "you are a support assistant answer from the context below returns are free within thirty days", "max_output": 100},
]


def run(argv):
    out = io.StringIO()
    with redirect_stdout(out):
        code = main(argv)
    return code, out.getvalue()


class CliTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "requests.json"
        self.path.write_text(json.dumps(REQUESTS), encoding="utf-8")

    def test_simulate_prints_one_row_per_request(self):
        code, text = run(["simulate", "--requests", str(self.path), "--capacity", "40"])
        self.assertEqual(code, 0)
        self.assertIn("r1", text)
        self.assertIn("requests,", text)

    def test_simulate_accepts_a_chosen_order(self):
        code, text = run(["simulate", "--requests", str(self.path), "--capacity", "40", "--order", "lex"])
        self.assertEqual(code, 0)
        self.assertIn("cached", text)

    def test_plan_compares_the_orderings(self):
        code, text = run(["plan", "--requests", str(self.path), "--capacity", "40"])
        self.assertEqual(code, 0)
        self.assertIn("input order", text)
        self.assertIn("lexicographic", text)
        self.assertIn("greedy chain", text)

    def test_plan_can_search_exactly(self):
        code, text = run(["plan", "--requests", str(self.path), "--capacity", "40", "--exact"])
        self.assertEqual(code, 0)
        self.assertIn("best of all orders", text)

    def test_a_non_list_file_is_refused(self):
        bad = Path(self.dir.name) / "bad.json"
        bad.write_text('{"id": "r1"}', encoding="utf-8")
        with self.assertRaises(SystemExit):
            run(["simulate", "--requests", str(bad), "--capacity", "40"])


if __name__ == "__main__":
    unittest.main()
