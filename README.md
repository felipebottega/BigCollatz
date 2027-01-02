# BigCollatz

BigCollatz uses algebra to check whether a pattern of Collatz steps could
bring a number back to where it started.

The Collatz rule is simple. If a number is even, divide it by 2. If it is
odd, multiply it by 3 and add 1. The known loop is `1 → 4 → 2 → 1`.
Finding a different loop of positive numbers would disprove the conjecture.

## How the search works

The patterns describe steps between odd numbers. To reach the next odd number,
apply `3n+1` and divide by 2 until the result is odd. For example, the odd
terms `27 → 41 → 31 → 47 → 71` go up, down, then up twice. Those last two
increases belong to the same uphill stretch.

1. **Check the search range.** The program uses known bounds to see whether
   the chosen step limit leaves room for a cycle in the families it samples.
2. **Build different patterns.** Some start with a checked stretch around
   a valley. Others are sampled without a fixed starting stretch.
3. **Check each pattern.** The program uses small remainders and bounds on
   the values at the valleys to rule out patterns that cannot close. When
   those checks cannot decide, it tests the full equation in pieces using remainders.
4. **Refine the search.** The program varies the number of odd steps,
   divisions and the order of blocks. Up to four parents with different
   ratios of divisions to odd steps guide the next level. The search
   reserves slots for fresh patterns and renews part of the parent set.

The score tells us how closely a pattern matches one requirement for
closing a cycle. A pattern can score well and still fail to close. See the
[mathematical guide](ALGEBRAIC_PROJECT.md) for the score and its limits.

## Lower bound for a nontrivial cycle

If a different loop exists, it contains at least **72,057,431,991 odd steps**
and **186,265,759,595 total steps**. The total counts every multiply-and-add
operation and every division by 2. See the [derivation](ALGEBRAIC_PROJECT.md#lower-bound-for-a-nontrivial-cycle)
and [Barina's verification (2025)](https://doi.org/10.1007/s11227-025-07337-0).

## Try it

From the project directory, with Python 3.11 or newer:

```bash
python -m collatz_algebra.cli --search-cycles 200000000000 \
  --cases-per-level 24 --depth 3 --seed 0 \
  --checkpoint-dir search-checkpoints --output search.json
```

- `--search-cycles` sets the maximum number of odd steps per pattern.
- `--cases-per-level` sets the maximum number of distinct patterns per level.
- `--depth` sets the number of levels.
- `--seed` controls sampling for a given initial proof set.
- `--checkpoint-dir` saves progress on modular proofs. Rerun the same
  command with the same settings to resume those checks.

At 200 billion, the mathematical bound requires at least 3,543,773,083
ups and an equal number of downs. The sampler can work at that scale.
The default sampler packs sequences into repeated blocks.
With `--independent-runs`, it samples the steps individually so the divisions
can vary even within one downhill stretch. That can take much more memory.

Each level counts repeated proposals in `duplicate_attempts`,
even when a retry succeeds. `exhausted_slots` counts positions where none
of four attempts produced a new pattern outside the loaded exclusions.

In the terminal, `improved` counts children with a smaller positive margin
than their parent. `exact checks` counts calls to the final verifier.
The JSON levels include `improved_children`, `exact_verifications`,
`modular_rejections`, `bound_rejections`, `elite_ids`, `elite_changes`
and `global_best_candidate_id`. Each candidate has a `root_id` for its
original ancestor. Parent ranking considers failed congruences before
margin, so the best margin can belong to a candidate outside the elite.

Look at `totals` and `levels` in the JSON report. A completed search gives
each candidate a score and an exact decision. One nonzero remainder
rules out a proposed starting value. A cycle is confirmed only when the
zero remainders prove the equation holds exactly. The verifier avoids
building the giant coefficients or multiplying all the moduli together.
Confirmation can still require many checks. An interruption leaves the
current candidate undecided.

Run the tests with `python -m unittest discover -v`. Install the optional
GMP/MPFR dependency with `python -m pip install '.[large]'` to include the
independent giant-word audit.

## Certified families

The CLI saves proven exclusions in `impossible_families.json` beside the
reports. Each completed search can add one proof per candidate rejected
by a modular check. A proof covers infinitely many words. The search
continues to sample candidates and verify closure as usual outside those
classes. It never excludes a whole ratio, run count, or statistical group
based on one failed candidate.

A family specifies the modular action of a prefix and the residues of the
division count and length of the final repeated step. For example, one
proof modulo 47 excludes every word `1^u 2^w 1^v 3^z` where all four
positive lengths are 1 modulo 46. The [proof and example](ALGEBRAIC_PROJECT.md#periodic-family-certificates)
explain what a record guarantees.

At startup every record is checked again. Before evaluating a proposal,
the search tests membership in the loaded families and cross-checks any
match against the original word. A match consumes a proposal attempt,
leaving the remaining attempts for another pattern. It cannot enter the
elite. A run can therefore evaluate fewer candidates than requested.
A missed match only costs work. Other rotations or encodings may take
different paths through the filters.

With a nonempty store, the generator combines the seed with the number
of loaded proofs so that a growing store changes the proposal sequence.
Before building a word, it prefers step counts that cannot match any
loaded certificate with modulus at most 97. This preference applies to
fresh counts and count mutations. It still samples other counts and
checks completed proposals against **all** loaded moduli.

Each level reports `count_redraws`, the number of extra count pairs drawn
during generation. These are sampling choices. Only a verified match on
a complete proposal counts as a `proven_family_skips` entry. The limit
remains four complete proposal attempts per slot.

- `--no-family-guidance` keeps the original sampling sequence for the
  same seed and initial store while retaining family checks and learning.
- `--family-store PATH` selects a shared JSON file across output directories.
- `--no-family-store` disables both reading and writing family proofs.
- The same seed reproduces the same proposals given the same settings and
  initial proof set. Preserve a copy of that set for replay or checkpoint
  resumption. Existing proofs apply even if the prime limit later decreases.
- Both reports show `family_proofs` counts and `proven_family_skips` by level.
  The full report includes matched certificates and hit counts in
  `family_matches`. Skips are separate from evaluated and rejected counts.

New proofs take effect on the next run. The CLI merges and atomically
replaces the file at completion. A malformed or unverified record stops
the run and leaves the file untouched. A temporary `.lock` file serializes
writers. If a crash leaves it behind, check that no writer is active before
removing the lock. Search timing excludes loading and saving the store.

## Search reports

Each completed search writes two JSON files and prints their paths.
The default base name is `search.json`. Use `--output` to choose another
directory or base name. The example above produces both files below.

- `search_200000000000_24_3_0.json` contains the full report.
- `search.summary_200000000000_24_3_0.json` contains the compact summary.

The suffix records the odd-step ceiling, cases per level, depth and seed.
Reusing the same base and four settings replaces both files.

The summary keeps the settings, totals, best margin and level statistics.
It counts distinct ratios of divisions to odd steps and lists the ten most
frequent ratios that reached exact verification. Keep the original report
for individual candidates and certificates.

### Comparing runs

- `exact_ratio_frequencies` counts every reduced S/K ratio reaching final
  verification. Intersect the keys from two summaries to measure overlap.
- `exact_pattern_hashes` lists one SHA-256 digest per final check in candidate
  order. It covers the stored runs, packed groups and insertion point.
  Different rotations or encodings of the same cycle can have different hashes.
- `parent_exact_verifications` counts final checks by direct parent ID within
  this run. Fresh proposals use the key `independent`.
- `elapsed_seconds` measures wall time spent searching, excluding summary
  generation and file output. `exact_verification_seconds` measures the
  portion spent inside `verify_exact`. Both reports include these timings.
