"""Command-line entry point for Monte Carlo cycle search."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter
from typing import Sequence

from .families import FamilyStore
from .modular_closure import DEFAULT_MODULUS_BITS
from .reports import report_path, summarize
from .search import SearchTiming, DEFAULT_CASES_PER_LEVEL, DEFAULT_DEPTH, search_cycles
from .sieve import DEFAULT_PRIME_LIMIT


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="collatz-algebra",
        description="Generate and evaluate Collatz cycle patterns with Monte Carlo search",
    )
    parser.add_argument(
        "--search-cycles",
        required=True,
        type=int,
        metavar="MAX_ODD_STEPS",
        help="maximum odd steps per candidate",
    )
    parser.add_argument(
        "--cases-per-level", type=int, default=DEFAULT_CASES_PER_LEVEL,
        help="maximum number of distinct candidates evaluated per level",
    )
    parser.add_argument(
        "--depth", type=int, default=DEFAULT_DEPTH,
        help="number of search levels",
    )
    parser.add_argument("--seed", type=int, default=0, help="seed for reproducible sampling")
    parser.add_argument(
        "--independent-runs", action="store_true",
        help="sample arbitrary individual downhill exponents without requiring an anchor",
    )
    parser.add_argument(
        "--prime-limit",
        type=int,
        default=DEFAULT_PRIME_LIMIT,
        help="scan primes through this value for divisors of the closure coefficient",
    )
    parser.add_argument(
        "--modulus-bits", type=int, default=DEFAULT_MODULUS_BITS,
        help="target size of each prime-power modulus in the exact closure proof",
    )
    parser.add_argument(
        "--checkpoint-dir", type=Path,
        help="save modular proof progress and resume it when rerunning the same search",
    )
    parser.add_argument(
        "--output", type=Path, default=Path("search.json"),
        help="base filename for the full and compact JSON reports (default: search.json)",
    )
    storage = parser.add_mutually_exclusive_group()
    storage.add_argument("--family-store", type=Path,
                         help="proof JSON (default: impossible_families.json beside reports)")
    storage.add_argument("--no-family-store", action="store_true",
                         help="run without loading or learning family proofs")
    parser.add_argument("--no-family-guidance", action="store_true",
                        help="keep family checks and learning but use the original sampler")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        path = args.family_store or args.output.parent / "impossible_families.json"
        store = None if args.no_family_store else FamilyStore(path)
        timing = SearchTiming()
        start = perf_counter()
        report = search_cycles(
            args.search_cycles,
            cases_per_level=args.cases_per_level,
            depth=args.depth,
            seed=args.seed,
            prime_limit=args.prime_limit,
            independent_runs=args.independent_runs,
            modulus_bits=args.modulus_bits,
            checkpoint_dir=args.checkpoint_dir,
            timing=timing,
            family_store=store,
            family_guidance=not args.no_family_guidance,
        )
        report["elapsed_seconds"] = perf_counter() - start
        report["exact_verification_seconds"] = timing.exact_seconds
        if store is not None:
            for compact in (False, True):
                destination = report_path(args.output, report["settings"], summary=compact)
                if destination.resolve() == path.resolve():
                    parser.error("The family store must be separate from both reports")
            store.save()
    except ValueError as error:
        parser.error(str(error))
    except KeyboardInterrupt:
        print("Search interrupted before a complete report was produced.", file=sys.stderr)
        return 130
    except OSError as error:
        print(f"Could not access family store or checkpoint: {error}", file=sys.stderr)
        return 1
    except (MemoryError, OverflowError):
        print(
            "Exact search could not finish within this process's arithmetic or memory capacity.",
            file=sys.stderr,
        )
        return 1
    try:
        for compact in (False, True):
            destination = report_path(args.output, report["settings"], summary=compact)
            data = summarize(report) if compact else report
            with destination.open("w", encoding="utf-8") as stream:
                json.dump(data, stream, indent=2, sort_keys=not compact)
                stream.write("\n")
            print("Summary:" if compact else "Report:", destination)
    except OSError as error:
        print(f"Could not write {destination}: {error}", file=sys.stderr)
        return 1

    print("Conclusion:", report["conclusion"])
    print("Totals:", report["totals"])

    proofs = report["family_proofs"]
    if proofs is not None:
        print(f'Family proofs: {proofs["loaded"]} loaded, {proofs["learned"]} learned, '
              f'{proofs["skipped"]} proposals skipped')

    for level in report["levels"]:
        duplicates = level["duplicate_attempts"]
        slots = level["exhausted_slots"]
        print(f'Level {level["level"]}: {level["evaluated"]} evaluated, '
              f'{level["rejected"]} rejected, '
              f'{level["confirmed"]} confirmed, '
              f'{duplicates} duplicate attempt{"" if duplicates == 1 else "s"}, '
              f'{slots} exhausted slot{"" if slots == 1 else "s"}, '
              f'{level["proven_family_skips"]} family skips, '
              f'{level["count_redraws"]} count redraws, '
              f'{level["improved_children"]} improved, '
              f'{level["exact_verifications"]} exact checks')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
