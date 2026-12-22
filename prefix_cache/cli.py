"""Command line: simulate one order, or compare the orders."""

import argparse
import json
import sys

from .cache import Request, run
from .planner import compare_orders, greedy_order, input_order, lexicographic_order
from .tokens import tokenize

ORDERS = {
    "input": input_order,
    "lex": lexicographic_order,
    "greedy": greedy_order,
}


def load(path):
    with open(path, encoding="utf-8") as handle:
        raw = json.load(handle)
    if not isinstance(raw, list):
        raise SystemExit("%s must hold a JSON list of requests" % path)
    requests = []
    for item in raw:
        requests.append(
            Request(
                str(item["id"]),
                tuple(item["tokens"]) if "tokens" in item else tuple(tokenize(item["prompt"])),
                int(item.get("max_output", 0)),
            )
        )
    return requests


def cmd_simulate(args):
    requests = load(args.requests)
    simulation = run(ORDERS[args.order](requests), args.capacity)
    for row in simulation.rows:
        print(
            "  %-6s %3d prompt tokens, %3d cached, %3d fresh, $%.6f"
            % (row["id"], row["prompt_tokens"], row["cached_tokens"], row["fresh_tokens"], row["cost"])
        )
    print(simulation.describe())
    return 0


def cmd_plan(args):
    requests = load(args.requests)
    results = compare_orders(requests, args.capacity, exact=args.exact)
    cheapest = min(simulation.cost for _label, simulation in results)
    print("cache capacity: %d tokens, %d requests" % (args.capacity, len(requests)))
    for label, simulation in results:
        print(
            "  %-18s $%.6f  cached %3d/%3d  %s"
            % (
                label,
                simulation.cost,
                simulation.cached_tokens,
                simulation.prompt_tokens,
                "" if simulation.cost <= cheapest + 1e-12 else "+%.1f%%" % (100 * (simulation.cost / cheapest - 1)),
            )
        )
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="prefix-cache-planner",
        description="Simulate a prompt prefix cache and compare request orderings by cost.",
    )
    subs = parser.add_subparsers(dest="command", required=True)

    simulate = subs.add_parser("simulate", help="serve the requests in one order")
    simulate.add_argument("--requests", required=True)
    simulate.add_argument("--capacity", type=int, required=True, help="cache size in tokens")
    simulate.add_argument("--order", choices=sorted(ORDERS), default="input")
    simulate.set_defaults(func=cmd_simulate)

    plan = subs.add_parser("plan", help="compare orderings by cost")
    plan.add_argument("--requests", required=True)
    plan.add_argument("--capacity", type=int, required=True, help="cache size in tokens")
    plan.add_argument("--exact", action="store_true", help="also try every order (7 requests or fewer)")
    plan.set_defaults(func=cmd_plan)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
