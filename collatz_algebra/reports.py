"""Build full and compact search reports with matching filenames."""

import json
from collections import Counter
from hashlib import sha256
from fractions import Fraction
from pathlib import Path


def report_path(source: Path, settings: dict, *, summary: bool = False) -> Path:
    fields = ("max_odd_steps", "cases_per_level", "depth", "seed")
    suffix = "_" + "_".join(str(int(settings[key])) for key in fields)
    stem = source.stem.removesuffix(suffix)
    marker = ".summary" if summary else ""
    return source.with_name(f"{stem}{marker}{suffix}.json")


def _pattern_hash(item):
    """Fingerprint the stored blocks and insertion point independently of ancestry."""
    prefix = (item["anchor"] or {}).get("prefix_runs", 0)
    structure = [item["runs"], item["packed_runs"], prefix]
    encoded = json.dumps(structure, sort_keys=True, separators=(",", ":"))
    return sha256(encoded.encode("utf-8")).hexdigest()


def summarize(report):
    ratios = set()
    checks = Counter()
    hashes = []
    parents = Counter()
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
                hashes.append(_pattern_hash(item))
                parent = item["parent_id"]
                parents[str(parent) if parent is not None else "independent"] += 1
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
        "family_proofs": report.get("family_proofs"),
        "totals": report["totals"],
        "conclusion": report["conclusion"],
        "evaluated": len(report["candidates"]),
        "ratios": len(ratios),
        "exact_ratios": len(checks),
        "exact_results": reasons,
        "exact_ratio_frequencies": {str(k): v for k, v in checks.items()},
        "exact_pattern_hashes": hashes,
        "parent_exact_verifications": parents,
        "elapsed_seconds": report.get("elapsed_seconds"),
        "exact_verification_seconds": report.get("exact_verification_seconds"),
        "top_exact_ratios": {str(k): v for k, v in checks.most_common(10)},
        "best": best,
        "levels": levels,
    }
