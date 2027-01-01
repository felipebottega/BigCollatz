# Comparing compressed search policies

Run from the checkout with Python 3.12. Each command writes one JSON object per trial.
The comparison harness changes only the sampler and parent selection in its worker
processes. Every candidate goes through the production evaluator.

```bash
python -m benchmarks.refinement
python -m benchmarks.refinement finalists
python -m benchmarks.refinement renewal
```

We want different ratios to survive both the small-prime and gap filters.
Count distinct reduced ratios reaching exact verification **within each run**,
then sum those counts. Also track all exact calls, distinct ratios sampled,
strict margin improvements over a parent, and duplicate attempts.
These measures describe search coverage and cost. No experiment here
estimates the probability of a cycle. More calls can also mean slower searches.

## Count mutations

The screening grid crossed three mutations with three rankings and three
elite policies (unrestricted, one per original ancestor, one per ratio).
Each combination used seeds 7, 61 and 2026 at ceilings 5 × 10¹⁸ and 9 × 10⁴²,
10 slots × 7 levels, with a prime limit of 101. Each row sums 54 searches.
All mutations kept a separate chance to rearrange a word at fixed counts.

| Count proposal | Improved children | Ratios sampled | Exact calls | Ratios reaching exact |
| --- | ---: | ---: | ---: | ---: |
| Fresh draw from the count window | 135 | 2513 | 0 | 0 |
| Uniform smaller Farey index | 1181 | 3093 | 0 | 0 |
| Smaller index by binary band | 1180 | 2916 | 238 | 156 |

Uniform draws explored more ratios overall. Binary bands reached the narrow
region where the packed gap bound can stop ruling out candidates.

## Ranking and diversity

The finalists used binary bands, the default prime limit of 10,000, seeds
3, 17 and 83, both ceilings above and 12 slots × 10 levels. Each row
sums six searches. All exact calls in this stage came from the higher ceiling.
The unrestricted and ancestor-only policies allow equal ratios in the elite.
Here both finalists require distinct ratios. The ancestry preference first
takes distinct roots, then fills vacancies with other ratios.

| Ranking | Prefer different roots | Improved children | Ratios sampled | Exact calls | Ratios reaching exact |
| --- | --- | ---: | ---: | ---: | ---: |
| Margin | No | 211 | 430 | 9 | 8 |
| Margin | Yes | 209 | 461 | 8 | 8 |
| Margin, failures, capacity | No | 213 | 431 | 9 | 7 |
| Margin, failures, capacity | Yes | 208 | 482 | 10 | 9 |
| Failures, margin, capacity | No | 279 | 529 | 55 | 21 |
| Failures, margin, capacity | Yes | 284 | 532 | 37 | 15 |

Failures count failed targeted congruences. Capacity is the packed gap upper
bound (larger wins ties). The number of applicable primes varies by ratio.
Zero failures can mean no primes applied. This ranking intentionally favors
ratios with fewer observed obstructions, which can depend on the prime limit.

## Renewal

At 9 × 10⁴², some high-ranked ratios held their seats for many levels.
We compared reserving two seats for the leaders and preferring current
candidates for the remaining seats against retaining all four leaders.
We also tried starting one third of count mutations from a fresh draw
before shrinking the index. Rows sum seeds 3, 17 and 83 with 16 slots ×
12 levels and prime limit 10,000. All use failures first and distinct ratios.

| Restart | Renew | Improved children | Ratios sampled | Exact calls | Ratios reaching exact |
| --- | --- | ---: | ---: | ---: | ---: |
| No | No | 206 | 414 | 77 | 18 |
| No | Yes | 214 | 416 | 69 | 25 |
| Yes | No | 180 | 446 | 80 | 21 |
| Yes | Yes | 185 | 446 | 48 | 11 |

Renewal without extra restarts reached the most distinct ratios at the
verifier in these trials. This is the selected policy. Differences on
three seeds do not establish a universal ranking.

## Validation on separate seeds

Use the same harness with either source tree on the import path.
The validation stage runs the selected checkout directly without patches.

```bash
base=$(mktemp -d)
git archive 12be574 collatz_algebra | tar -x -C "$base"
PYTHONPATH="$base" python benchmarks/refinement.py validation
python -m benchmarks.refinement validation
```

Seeds 101, 307 and 997, 16 slots × 10 levels, prime limit 10,000.
Each pair of columns compares commit 12be574 with the selected policy.

| Ceiling | Previous ratios | Selected ratios | Previous exact calls | Selected exact calls |
| --- | ---: | ---: | ---: | ---: |
| 2 × 10¹¹ | 6 | 6 | 0 | 0 |
| 5 × 10¹⁸ | 210 | 361 | 0 | 0 |
| 10²⁶ | 209 | 377 | 14 | 25 |
| 9 × 10⁴² | 210 | 372 | 0 | 42 |

The previous search evaluated 1,914 patterns with 63 duplicate attempts
and zero improved children. The selected policy evaluated 1,920 with two
duplicate attempts and 538 improved children. The narrower windows still
produced no final checks. The slot budgets were equal. CPU costs can vary.

## Full search at the largest ceiling

```bash
python -m collatz_algebra.cli --search-cycles 9000000000000000000000000000000000000000000 \
  --cases-per-level 100 --depth 30 --seed 3211 \
  --checkpoint-dir search-checkpoints --output search.json
```

| Metric | Previous report | Selected policy |
| --- | ---: | ---: |
| Evaluated | 2995 | 3000 |
| Duplicate attempts | 397 | 63 |
| Exhausted slots | 5 | 0 |
| Distinct ratios | 1086 | 1209 |
| Improved children | 0 | 1288 |
| Modular rejections | 2766 | 2251 |
| Packed gap rejections | 229 | 231 |
| Final checks | 0 | 518 |
| Distinct ratios reaching final checks | 0 | 19 |
| Confirmed cycles | 0 | 0 |

All 518 final checks proved nonintegral closure by directed binary intervals.
498 used a rotated word. None needed a modular residual proof or a checkpoint.
The selected search took about 113 seconds on a shared two-core environment.
It reached the smallest possible positive margin at this ceiling in level 3.
Subsequent improvements are relative to a parent. Many final checks still
share ratios, even with distinct parents. The search samples compressed
families and gives no exhaustive coverage guarantee.
