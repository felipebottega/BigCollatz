"""Cross-check proof generation, validation and pre-evaluation pruning."""

import json
import tempfile
import unittest
from itertools import product
from pathlib import Path
from unittest.mock import patch

from collatz_algebra.cli import main
from collatz_algebra.families import FamilyStore
from collatz_algebra.family_proof import FamilyProof, normalized, suffix_period
from collatz_algebra.grammar import Concat, Repeat, Step
from collatz_algebra.search import AnchoredPattern, Run, search_cycles
from collatz_algebra.sieve import analyze


def blocks(*pairs):
    return Concat(tuple(Repeat(Step(d), n) for d, n in pairs))


def direct(x, steps, p):
    """Independent small-domain oracle. No grammar or affine evaluator."""
    for d in steps:
        x = (3 * x + 1) * pow(2**d, -1, p) % p
    return x


class FamilyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "proofs.json"
        self.example = blocks((1, 1), (2, 1), (1, 1), (3, 1))

    def learn(self, word, p):
        store = FamilyStore(self.path)
        store.learn(word, analyze(word, moduli=[p]))
        store.save()
        return FamilyStore(self.path)

    def test_infinite_class_and_changed_prefix(self):
        store = self.learn(self.example, 47)
        self.assertEqual(len(store.known), 1)
        multiple = 46 * 10**100
        other = blocks((1, 1 + multiple), (2, 47), (1, 93), (3 + multiple, 47))
        self.assertTrue(store.excludes(other))
        # Identical counts and suffix, different prefix map.
        self.assertFalse(store.excludes(blocks((2, 1), (1, 2), (3, 1))))
        self.assertFalse(store.excludes(blocks((2, 1), (2, 1))))
        self.assertFalse(store.excludes(blocks((1, 1), (2, 1), (1, 1), (3, 2))))

    def test_independent_arithmetic_disagreement_aborts_pruning(self):
        store = self.learn(self.example, 47)
        same_counts = blocks((2, 1), (1, 2), (3, 1))
        # Simulate a broken membership evaluator reporting a false match.
        with patch("collatz_algebra.families.normalized", return_value=(34, 22)):
            with self.assertRaisesRegex(ValueError, "disagrees"):
                store.excludes(same_counts)
        self.assertFalse(store.hits)

        # A genuine fixed point must never be skipped, even with a false match.
        store = self.learn(blocks((1, 1), (3, 1), (2, 2)), 5)
        with patch("collatz_algebra.families.normalized", return_value=(4, 0)):
            with self.assertRaisesRegex(ValueError, "disagrees"):
                store.excludes(blocks((2, 2), (2, 2)))
        self.assertFalse(store.hits)

    def test_translation_needs_additive_period(self):
        # 2^3 = 3 mod 5. Each step adds 2. A length of 10 gives the identity.
        store = self.learn(blocks((3, 5), (3, 1)), 5)
        self.assertEqual(suffix_period(5, 3), 5)
        self.assertTrue(store.excludes(blocks((3, 5), (3, 6))))
        self.assertFalse(store.excludes(blocks((3, 5), (3, 5))))

    def test_exhaustive_small_domain(self):
        for p in (5, 7, 11, 13):
            path = self.path.with_name(f"{p}.json")
            store = FamilyStore(path)
            samples = []
            for u, v, d, n in product(range(1, 5), range(1, 5), range(1, 5), range(1, 7)):
                steps = [u, v] * 3 + [d] * n
                prefix = Repeat(blocks((u, 1), (v, 1)), 3)
                word = Concat((prefix, Repeat(Step(d), n)))
                a, b = normalized(word, p)
                images = [direct(x, steps, p) for x in range(p)]
                self.assertEqual(images, [(a * x + b) % p for x in range(p)])
                impossible = all(y != x for x, y in enumerate(images))
                store.learn(word, analyze(word, moduli=[p]))
                samples.append((word, impossible))
            store.save()
            restored = FamilyStore(path)
            for word, impossible in samples:
                self.assertEqual(restored.excludes(word), impossible)

    def test_no_false_exclusion_from_invalid_json_or_unproved_claim(self):
        self.learn(self.example, 47)
        data = json.loads(self.path.read_text())
        proof = data["proofs"][0]
        for field, value in (("modulus", 9), ("prefix_multiplier", 0),
                             ("repeat_residue", True), ("division_residue", -1)):
            invalid = dict(data, proofs=[proof, dict(proof, **{field: value})])
            self.path.write_text(json.dumps(invalid))
            with self.assertRaises(ValueError):
                FamilyStore(self.path)
        # Correctly typed and in range, but the composition is the identity.
        with self.assertRaises(ValueError):
            FamilyProof(5, 3, 0, 1, 0).verify()
        self.path.write_text("{")
        with self.assertRaises(ValueError):
            FamilyStore(self.path)
        self.assertEqual(self.path.read_text(), "{")

    def test_merge_and_atomic_write_failure(self):
        first = FamilyStore(self.path)
        second = FamilyStore(self.path)
        first.learn(self.example, analyze(self.example, moduli=[47]))
        other = blocks((3, 5), (3, 1))
        second.learn(other, analyze(other, moduli=[5]))
        first.save()
        saved = self.path.read_bytes()
        with patch("collatz_algebra.families.os.replace", side_effect=OSError):
            with self.assertRaises(OSError):
                second.save()
        self.assertEqual(self.path.read_bytes(), saved)
        second.save()
        self.assertEqual(len(FamilyStore(self.path).known), 2)

    def test_cli_snapshot_reuse_and_opt_out(self):
        base = self.path.parent / "search.json"
        args = ["--search-cycles", "200000000000", "--seed", "200",
                "--cases-per-level", "10", "--depth", "2", "--output", str(base)]

        def run(*extra):
            self.assertEqual(main(args + list(extra)), 0)
            return json.loads(next(base.parent.glob("search_*.json")).read_text())

        first = run()
        self.assertGreater(first["family_proofs"]["learned"], 0)
        self.assertEqual(first["family_proofs"]["skipped"], 0)
        second = run()
        stats = second["family_proofs"]
        self.assertEqual(stats["loaded"], first["family_proofs"]["learned"])
        self.assertGreater(stats["skipped"], 0)
        self.assertEqual(stats["skipped"], sum(m["skipped"] for m in second["family_matches"]))
        self.assertEqual(stats["skipped"], sum(l["proven_family_skips"] for l in second["levels"]))
        summary = json.loads(next(base.parent.glob("search.summary_*.json")).read_text())
        self.assertEqual(summary["family_proofs"], stats)
        path = base.parent / "impossible_families.json"
        saved = path.read_bytes()
        self.assertEqual(run("--no-family-store")["candidates"], first["candidates"])
        self.assertEqual(saved, path.read_bytes())

    def test_skips_before_evaluation_and_refills_slot(self):
        store = self.learn(self.example, 47)
        covered = AnchoredPattern((Run(1, 2, 1), Run(1, 3, 1)), 0, None)
        different = AnchoredPattern((Run(2, 2, 1),), 0, None)
        with patch("collatz_algebra.search._sample_pattern", side_effect=[covered, different]):
            result = search_cycles(200_000_000_000, cases_per_level=1, depth=1,
                                   prime_limit=5, family_store=store)
        self.assertEqual(result["levels"][0]["proven_family_skips"], 1)
        self.assertEqual(result["candidates"][0]["runs"], [["2", 2, "1"]])
        with patch("collatz_algebra.search._sample_pattern", return_value=covered), \
                patch("collatz_algebra.search._evaluate_pattern") as evaluate:
            result = search_cycles(200_000_000_000, cases_per_level=1, depth=1,
                                   family_store=FamilyStore(self.path))
            evaluate.assert_not_called()
        self.assertEqual(result["levels"][0]["exhausted_slots"], 1)
        self.assertEqual(result["family_proofs"]["skipped"], 4)
        self.assertEqual(result["conclusion"], "no_candidates")
