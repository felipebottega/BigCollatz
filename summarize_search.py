"""Write a compact summary of a completed BigCollatz search."""

import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path


def summarize(report):
    ratios = set()
    checks = Counter()
    reasons = Counter()
    best = None
    candidates = iter(report["candidates"])
    levels = []
    for level in report["levels"]:
        for _ in range(level["evaluated"]):
            item = next(candidates, None)
            if item is None or item["level"] != level["level"]:
                raise ValueError("Candidate order or count does not match the levels")
            analysis = item["analysis"]
            counts = analysis["counts"]
            ratio = Fraction(int(counts["total_divisions"]), int(counts["odd_steps"]))
            ratios.add(ratio)
            if "exact_verification" in analysis:
                checks[ratio] += 1
                exact = analysis["exact_verification"]
                reasons[exact.get("reason") or exact["conclusion"]] += 1
            if item["id"] == report["best_candidate_id"]:
                best = {key: item[key] for key in ("id", "level", "closure_margin_per_step")}
        summary = {key: value for key, value in level.items() if key != "families"}
        summary["cumulative_ratios"] = len(ratios)
        summary["cumulative_exact_ratios"] = len(checks)
        levels.append(summary)
    if next(candidates, None) is not None:
        raise ValueError("Unexpected candidates after the last level")
    return {
        "settings": report["settings"],
        "totals": report["totals"],
        "conclusion": report["conclusion"],
        "evaluated": len(report["candidates"]),
        "ratios": len(ratios),
        "exact_ratios": len(checks),
        "exact_results": reasons,
        "top_exact_ratios": {str(k): v for k, v in checks.most_common(10)},
        "best": best,
        "levels": levels,
    }


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("Usage: python summarize_search.py [search.json]")
    source = Path(sys.argv[1] if len(sys.argv) == 2 else "search.json")
    try:
        with source.open(encoding="utf-8") as stream:
            result = summarize(json.load(stream))
        fields = ("max_odd_steps", "cases_per_level", "depth", "seed")
        suffix = "_".join(str(int(result["settings"][key])) for key in fields)
        destination = source.with_name(f"{source.stem}.summary_{suffix}.json")
        destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as error:
        sys.exit(f"Could not summarize {source}: {error}")
    print(destination)
