# prefix-cache-planner

A prefix cache simulation for LLM prompts, and a measurement of how much the request order alone changes the bill.

```
$ python3 demo.py
requests: 9, prompt tokens each: [17, 26, 27, 28, 29, 32]
prices per million tokens: fresh $3.00, cached $0.30

cache capacity: 60 tokens
  input order    $0.000420  cached 111 of 240 tokens (46%), 6 evictions
  lexicographic  $0.000331  cached 144 of 240 tokens (60%), 4 evictions
  greedy chain   $0.000331  cached 144 of 240 tokens (60%), 4 evictions
  ordering the same requests better saves 21%

exact check on the first 6 requests, capacity 60:
  input order        $0.000302
  lexicographic      $0.000270
  greedy chain       $0.000270
  best of all orders $0.000270

per-request detail, input order at capacity 60:
  r1    0 cached of 32 prompt tokens
  r2   11 cached of 27 prompt tokens
  r3   23 cached of 29 prompt tokens
  r4   11 cached of 26 prompt tokens
  r5   22 cached of 28 prompt tokens
  r6   11 cached of 29 prompt tokens
  r7   11 cached of 26 prompt tokens
  r8   11 cached of 17 prompt tokens
  r9   11 cached of 26 prompt tokens
```

No dependencies, no API key. Python 3.9 or newer, standard library only.

## Why the order matters

Prompts are trees. Every request that opens with the same system prompt shares those nodes, so reading them once and reusing them is the whole idea behind prefix caching, and cached input tokens are billed at a fraction of fresh ones (the defaults here are $3.00 and $0.30 per million).

The cache has a token budget. When it is full the least recently used prefix goes, and so does everything under it, because a prefix without its ancestors cannot be matched. That makes the arrival order a cost decision: two requests that share a 40 token preamble cost almost nothing apart and full price with an unrelated request between them, if the cache is small enough to evict.

On the bundled workload, nine support requests over three short documents with a 60 token cache, grouping requests that share a document costs 21% less than the order they arrived in. Nothing about the requests changed. Only the order.

## Command line

```
$ python3 -m prefix_cache plan --requests data/requests.json --capacity 60
cache capacity: 60 tokens, 9 requests
  input order        $0.000420  cached 111/240  +26.9%
  lexicographic      $0.000331  cached 144/240  
  greedy chain       $0.000331  cached 144/240  
```

`plan` compares the arrival order, a lexicographic sort of the token sequences, and a greedy chain that puts each request next to the one it shares the most prefix with. `--exact` adds the cheapest of all possible orders, which is a brute force over permutations and is therefore limited to seven requests: it is there to check the cheap heuristics, not to run in production.

`simulate` serves the requests in one chosen order and prints the per-request bill:

```
$ python3 -m prefix_cache simulate --requests data/requests.json --capacity 60 --order lex
  r8      17 prompt tokens,   0 cached,  17 fresh, $0.000051
  r6      29 prompt tokens,  11 cached,  18 fresh, $0.000057
  r1      32 prompt tokens,  23 cached,   9 fresh, $0.000034
  r3      29 prompt tokens,  23 cached,   6 fresh, $0.000025
  r9      26 prompt tokens,  11 cached,  15 fresh, $0.000048
  r5      28 prompt tokens,  22 cached,   6 fresh, $0.000025
  r2      27 prompt tokens,  22 cached,   5 fresh, $0.000022
  r7      26 prompt tokens,  11 cached,  15 fresh, $0.000048
  r4      26 prompt tokens,  21 cached,   5 fresh, $0.000021
9 requests, 240 prompt tokens, 144 cached (60.0%), 4 evictions, $0.000331
```

## What the numbers are, and are not

- Prices are per million tokens, defaults $3.00 fresh and $0.30 cached, both overridable through `PrefixCache(...)` or `run(..., fresh_price=, cached_price=)`. They are round numbers, not any provider's current rate card.
- Tokens are words, not model tokens. The cache only needs equal prefixes to produce equal keys, so words are enough to show the effect; a real tokenizer changes the counts, not the shape of the result.
- The cost is prompt cost only. Output tokens are billed per token and are not affected by prefix caching, so they are left out rather than mixed in.
- Eviction is LRU at prefix granularity, which is one plausible policy, not every provider's. A cache that evicts whole blocks of a fixed size will show different numbers.

## What the exact search found

On the first six requests the greedy chain and the lexicographic sort both reach $0.000270, which is the best of all 720 orderings. That is a small input and not a proof: the two heuristics are cheap and good, not optimal, and the point of shipping the brute force next to them is that the gap is measured rather than assumed.

## Layout

```
prefix_cache/tokens.py    word tokenizing and shared-prefix length
prefix_cache/cache.py     the prefix tree, LRU eviction, per-request billing
prefix_cache/planner.py   input, lexicographic and greedy orders, exact search
prefix_cache/cli.py       plan and simulate
data/requests.json        nine requests sharing a system prompt and three documents
demo.py                   the run printed above
```

## Tests

```
$ python3 -m unittest discover -s tests -p 'test_*.py'
Ran 43 tests in 0.018s

OK
```

The tests cover tokenizing, prefix matching against a partially shared prompt, LRU eviction and the descendant drop, capacity never being exceeded, per-request billing, the arithmetic of the totals, that a bigger cache never costs more, that grouping a shared prefix beats interleaving, that the exact search is no worse than all 120 orderings of five requests, and the CLI end to end.
