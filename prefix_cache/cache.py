"""A prefix cache with a token budget, and the bill that comes out of it.

The model of the thing: prompts are trees. Two requests that open with the same
text share every node down that shared text, so the work of reading it once can
be reused. The cache holds nodes up to a token budget; when it is full the least
recently used node goes, and so does everything below it, because a prefix
without its ancestors cannot be matched.
"""

from collections import OrderedDict
from dataclasses import dataclass, field as dc_field

from .tokens import prefix_length

# Dollars per million tokens. Fresh is what a prompt token costs with no cache;
# cached is the discounted rate for a token already in the cache.
FRESH_PRICE = 3.00
CACHED_PRICE = 0.30


@dataclass(frozen=True)
class Request:
    id: str
    tokens: tuple
    max_output: int = 0


@dataclass
class Simulation:
    """What one ordering of requests did to the cache."""

    order: tuple
    rows: list = dc_field(default_factory=list)
    evictions: int = 0

    @property
    def prompt_tokens(self):
        return sum(row["prompt_tokens"] for row in self.rows)

    @property
    def cached_tokens(self):
        return sum(row["cached_tokens"] for row in self.rows)

    @property
    def fresh_tokens(self):
        return self.prompt_tokens - self.cached_tokens

    @property
    def hit_rate(self):
        return self.cached_tokens / self.prompt_tokens if self.prompt_tokens else 0.0

    @property
    def cost(self):
        return (
            self.cached_tokens * CACHED_PRICE + self.fresh_tokens * FRESH_PRICE
        ) / 1_000_000

    def describe(self):
        return (
            "%d requests, %d prompt tokens, %d cached (%.1f%%), %d evictions, $%.6f"
            % (
                len(self.rows),
                self.prompt_tokens,
                self.cached_tokens,
                100 * self.hit_rate,
                self.evictions,
                self.cost,
            )
        )


class PrefixCache:
    """Prefix tree with LRU eviction, measured in tokens."""

    def __init__(self, capacity, fresh_price=FRESH_PRICE, cached_price=CACHED_PRICE):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.fresh_price = fresh_price
        self.cached_price = cached_price
        self.nodes = OrderedDict()
        self.evictions = 0

    def __len__(self):
        return len(self.nodes)

    def longest_prefix(self, tokens):
        """Length of the longest prefix of tokens that is in the cache."""
        tokens = tuple(tokens)
        best = 0
        for depth in range(1, len(tokens) + 1):
            if tokens[:depth] not in self.nodes:
                break
            best = depth
        return best

    def touch(self, tokens, upto):
        tokens = tuple(tokens)
        for depth in range(1, upto + 1):
            key = tokens[:depth]
            if key in self.nodes:
                self.nodes.move_to_end(key)

    def insert(self, tokens):
        """Cache every prefix of this prompt, then make room."""
        tokens = tuple(tokens)
        for depth in range(1, len(tokens) + 1):
            key = tokens[:depth]
            if key in self.nodes:
                self.nodes.move_to_end(key)
            else:
                self.nodes[key] = True
        self._evict()

    def _evict(self):
        while len(self.nodes) > self.capacity:
            oldest = next(iter(self.nodes))
            self._drop(oldest)
            self.evictions += 1

    def _drop(self, key):
        depth = len(key)
        doomed = [node for node in self.nodes if node[:depth] == key]
        for node in doomed:
            del self.nodes[node]

    def serve(self, request):
        """Bill one request against the cache and then cache its prompt."""
        cached = self.longest_prefix(request.tokens)
        self.touch(request.tokens, cached)
        fresh = len(request.tokens) - cached
        self.insert(request.tokens)
        return {
            "id": request.id,
            "prompt_tokens": len(request.tokens),
            "cached_tokens": cached,
            "fresh_tokens": fresh,
            "cost": (cached * self.cached_price + fresh * self.fresh_price) / 1_000_000,
        }


def run(requests, capacity, fresh_price=FRESH_PRICE, cached_price=CACHED_PRICE):
    """Serve the requests in the given order and report the bill."""
    cache = PrefixCache(capacity, fresh_price, cached_price)
    simulation = Simulation(tuple(request.id for request in requests))
    for request in requests:
        simulation.rows.append(cache.serve(request))
    simulation.evictions = cache.evictions
    return simulation
