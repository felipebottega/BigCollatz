import json
import tempfile
import unittest
from pathlib import Path

from collatz_algebra.cli import main
from collatz_algebra.reports import _pattern_hash


class ReportTests(unittest.TestCase):
    def test_fingerprint_tracks_structure_across_runs(self):
        item = dict(runs=[[1, 2, 1]], packed_runs=[dict(copies="3", runs=[[1, 3, 1]])],
                    anchor=None, id=1, parent_id=None)
        digest = _pattern_hash(item)
        self.assertEqual(digest, _pattern_hash(dict(item, id=42, parent_id=2)))
        self.assertNotEqual(digest, _pattern_hash(dict(item, anchor={"prefix_runs": 1})))
        self.assertNotEqual(digest, _pattern_hash(dict(item, runs=[[1, 3, 1]])))

    def test_giant_search_summary_balances(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory) / "search.json"
            self.assertEqual(main(["--search-cycles", str(9 * 10**42), "--seed", "3",
                                   "--cases-per-level", "8", "--depth", "4",
                                   "--prime-limit", "101", "--output", str(base)]), 0)
            summary = json.loads(next(base.parent.glob("search.summary_*.json")).read_text())
            report = json.loads(next(base.parent.glob("search_*.json")).read_text())
        total = sum(level["exact_verifications"] for level in report["levels"])
        self.assertGreater(total, 0)
        self.assertEqual(sum(summary["exact_ratio_frequencies"].values()), total)
        self.assertEqual(len(summary["exact_ratio_frequencies"]), summary["exact_ratios"])
        self.assertEqual(len(summary["exact_pattern_hashes"]), total)
        self.assertEqual(sum(summary["parent_exact_verifications"].values()), total)
        self.assertGreater(summary["exact_verification_seconds"], 0)
        self.assertLessEqual(summary["exact_verification_seconds"], summary["elapsed_seconds"])
        for field in ("elapsed_seconds", "exact_verification_seconds"):
            self.assertEqual(summary[field], report[field])
