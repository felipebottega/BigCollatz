"""Reproduce the policy comparisons described in benchmarks/README.md."""

import argparse
import json
from fractions import Fraction
from itertools import product
from multiprocessing import Pool
from unittest.mock import patch

from collatz_algebra import search as s


def summarize(report, args):
    ratios = []
    roots = []
    exact = set()
    improved = exact_calls = 0
    entries = report["candidates"]
    for item in entries:
        analysis = item["analysis"]
        counts = analysis["counts"]
        ratio = Fraction(int(counts["total_divisions"]), int(counts["odd_steps"]))
        parent = item["parent_id"]
        ratios.append(ratio)
        roots.append(roots[parent - 1] if parent else item["id"])
        if parent and ratio < ratios[parent - 1]:
            improved += 1
        if "exact_verification" in analysis:
            exact.add(ratio)
            exact_calls += 1

    levels = report["levels"]
    duplicates = sum(level["duplicate_attempts"] for level in levels)

    def diversity(values):
        if "elite_ids" in levels[0]:
            return sum(len({values[i - 1] for i in level["elite_ids"]})
                       for level in levels) / len(levels)

    return dict(params=args, improved=improved, ratios=len(set(ratios)), evaluated=len(entries),
                exact=exact_calls, exact_ratios=len(exact), roots=diversity(roots),
                elite=diversity(ratios), duplicates=duplicates,
                best=entries[report["best_candidate_id"] - 1]["closure_margin_per_step"])


def trial(args):
    mutation, score, niche, ceiling, seed, cases, depth, primes = args

    def run():
        report = s.search_cycles(ceiling, cases_per_level=cases, depth=depth,
                                 prime_limit=primes, seed=seed)
        return summarize(report, args)

    if mutation == "production":
        return run()

    def priority(entry):
        if score == "margin":
            return (entry.slope,)
        if score == "tie":
            return entry.slope, entry.failed, -entry.capacity
        return s._priority(entry)

    original_select = s._select_elite

    def select(pool, previous_ids):
        if niche == "renew":
            return original_select(pool, previous_ids)
        winners = {}
        ordered = sorted(pool, key=priority)
        if niche == "both":
            roots = set()
            for item in ordered:
                if item.root not in roots and item.slope not in winners:
                    winners[item.slope] = item
                    roots.add(item.root)
                    if len(winners) == 4:
                        return list(winners.values())
        for item in ordered:
            key = {"all": item.identifier, "root": item.root}.get(niche, item.slope)
            winners.setdefault(key, item)
            if len(winners) == 4:
                break
        return list(winners.values())

    original_mutation = s._mutate_counts

    def mutate(rng, window, k, divisions):
        if mutation == "fresh":
            return window.sample(rng)
        if mutation == "restart" and rng.randrange(3) == 0:
            k, divisions = window.sample(rng)
        return original_mutation(rng, window, k, divisions)

    smaller = s._smaller_index if mutation != "linear" else lambda rng, b: rng.randrange(1, b)
    with (
        patch.object(s, "_select_elite", select),
        patch.object(s, "_mutate_counts", mutate),
        patch.object(s, "_smaller_index", smaller),
    ):
        return run()


def jobs(stage):
    ceilings = [5 * 10**18, 9 * 10**42]
    scores = ["margin", "tie", "filters"]
    if stage == "validation":
        return [("production", None, None, m, seed, 16, 10, 10000)
                for m in (2 * 10**11, 5 * 10**18, 10**26, 9 * 10**42)
                for seed in (101, 307, 997)]
    if stage == "renewal":
        return [(mutation, "filters", niche, 9 * 10**42, seed, 16, 12, 10000)
                for mutation, niche, seed in product(["log", "restart"], ["ratio", "renew"],
                                                     [3, 17, 83])]
    if stage == "finalists":
        return [("log", score, niche, m, seed, 12, 10, 10000)
                for score, niche, m, seed in product(scores, ["ratio", "both"], ceilings,
                                                      [3, 17, 83])]
    configs = product(["fresh", "linear", "log"], scores, ["all", "root", "ratio"])
    return [(*config, m, seed, 10, 7, 101) for config in configs
            for m in ceilings for seed in (7, 61, 2026)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", nargs="?", default="screen",
                        choices=["screen", "finalists", "renewal", "validation"])
    stage = parser.parse_args().stage
    with Pool(2) as workers:
        for result in workers.imap(trial, jobs(stage)):
            print(json.dumps(result), flush=True)
