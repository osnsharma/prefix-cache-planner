"""Compare request orderings on a small support-desk workload."""

import json
from pathlib import Path

from prefix_cache.cache import Request
from prefix_cache.planner import compare_orders
from prefix_cache.tokens import tokenize

raw = json.loads(Path("data/requests.json").read_text(encoding="utf-8"))
requests = [Request(item["id"], tuple(tokenize(item["prompt"])), item["max_output"]) for item in raw]

print("requests: %d, prompt tokens each: %s" % (len(requests), sorted({len(r.tokens) for r in requests})))
print("prices per million tokens: fresh $%.2f, cached $%.2f" % (3.00, 0.30))

capacity = 60
print("\ncache capacity: %d tokens" % capacity)
results = compare_orders(requests, capacity)
cheapest = min(simulation.cost for _label, simulation in results)
for label, simulation in results:
    print(
        "  %-14s $%.6f  cached %3d of %3d tokens (%.0f%%), %d evictions"
        % (
            label,
            simulation.cost,
            simulation.cached_tokens,
            simulation.prompt_tokens,
            100 * simulation.hit_rate,
            simulation.evictions,
        )
    )
print("  ordering the same requests better saves %.0f%%" % (100 * (1 - cheapest / results[0][1].cost)))

small = requests[:6]
print("\nexact check on the first 6 requests, capacity %d:" % capacity)
for label, simulation in compare_orders(small, capacity, exact=True):
    print("  %-18s $%.6f" % (label, simulation.cost))

print("\nper-request detail, input order at capacity %d:" % capacity)
from prefix_cache.cache import run

for row in run(requests, capacity).rows:
    print(
        "  %-4s %2d cached of %2d prompt tokens"
        % (row["id"], row["cached_tokens"], row["prompt_tokens"])
    )
