"""Discover, validate and persist modular obstructions between searches."""

import json
import os
import tempfile
import time
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from .family_proof import FamilyProof, normalized, split_suffix, suffix_period
from .grammar import Word, counts
from .modular import evaluate_mod

_SCHEMA = "collatz-affine-suffix-v1"


def _load(path: Path) -> set[FamilyProof]:
    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return set()
    try:
        data = json.loads(content)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"Unreadable family store: {path}") from exc
    if (not isinstance(data, dict) or data.get("schema") != _SCHEMA
            or not isinstance(data.get("proofs"), list)):
        raise ValueError(f"Unrecognized family store: {path}")
    proofs = set()
    for index, record in enumerate(data["proofs"]):
        try:
            proof = FamilyProof(**record)
            proof.verify()
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid family proof at index {index} in {path}") from exc
        proofs.add(proof)
    return proofs


class FamilyStore:
    """Use a fixed snapshot for the run. New proofs apply to subsequent runs."""

    def __init__(self, path: Path):
        self.path = path
        self.known = _load(path)
        self.learned: set[FamilyProof] = set()
        self.hits: Counter[FamilyProof] = Counter()
        self.index: dict[int, dict[tuple[int, int], dict[tuple[int, int], FamilyProof]]] = {}
        for proof in sorted(self.known):
            key = proof.division_residue, proof.repeat_residue
            bucket = self.index.setdefault(proof.modulus, {}).setdefault(key, {})
            bucket[proof.prefix_multiplier, proof.prefix_additive] = proof

    def excludes(self, word: Word) -> bool:
        if not self.index:
            return False
        prefix, division, repeats = split_suffix(word)
        k, s = counts(word)
        for m, suffixes in self.index.items():
            d = division % (m - 1)
            # The certified period is either m-1 or m. Test both keys
            # before computing a modular inverse for an unseen exponent.
            if (d, repeats % (m - 1)) not in suffixes and (d, repeats % m) not in suffixes:
                continue
            n = repeats % suffix_period(m, d)
            bucket = suffixes.get((d, n))
            if not bucket:
                continue
            # Cheap necessary condition only. Never prune on counts alone.
            if pow(3, k % (m - 1), m) != pow(2, s % (m - 1), m):
                continue
            proof = bucket.get(normalized(prefix, m))
            if proof is not None:
                # Cross-check the original, unsplit word with the raw evaluator.
                raw = evaluate_mod(word, m)
                expected = proof.verify() * raw.denominator % m
                if raw.multiplier != raw.denominator or raw.additive != expected or not expected:
                    raise ValueError("Family membership disagrees with direct arithmetic")
                self.hits[proof] += 1
                return True
        return False

    def learn(self, word: Word, analysis: dict) -> None:
        for check in analysis["modular_checks"]:
            if check["passed"]:
                continue
            m = int(check["modulus"])
            prefix, division, repeats = split_suffix(word)
            d = division % (m - 1)
            n = repeats % suffix_period(m, d)
            residue = evaluate_mod(prefix, m)
            inv = pow(residue.denominator, -1, m)
            a = residue.multiplier * inv % m
            b = residue.additive * inv % m
            proof = FamilyProof(m, d, n, a, b)
            proof.verify()
            if normalized(prefix, m) != (a, b):
                raise ValueError("Independent prefix check failed")
            self.learned.add(proof)
            # One certified family per rejected word keeps discovery bounded.
            return

    def stats(self) -> dict:
        return {
            "path": str(self.path),
            "loaded": len(self.known),
            "learned": len(self.learned),
            "matched_families": len(self.hits),
            "skipped": self.hits.total(),
        }

    def matches(self) -> list[dict]:
        return [{"proof": asdict(proof), "skipped": count}
                for proof, count in self.hits.most_common()]

    def save(self) -> None:
        if not self.learned:
            return
        # Serialize only the read/merge/replace transaction across processes.
        lock = self.path.with_name(self.path.name + ".lock")
        deadline = time.monotonic() + 30
        while True:
            try:
                lock.touch(exist_ok=False)
                break
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.1)
        try:
            proofs = _load(self.path) | self.learned
            with tempfile.TemporaryDirectory(dir=self.path.parent) as directory:
                tmp = Path(directory) / "proofs.json"
                with tmp.open("w", encoding="utf-8") as stream:
                    json.dump({"schema": _SCHEMA, "proofs": [asdict(p) for p in sorted(proofs)]},
                              stream, indent=2)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(tmp, self.path)
        finally:
            lock.unlink()
