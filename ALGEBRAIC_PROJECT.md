# Algebraic Collatz model

BigCollatz studies cycle patterns by recording the number of divisions by
two between successive odd terms.

## What is a family?

Apply $3x+1$ to an odd number $x$, then divide by two until the result is
odd. An entry in the pattern records how many divisions this takes. A
family is a template for arranging those entries. Choosing the lengths
of its blocks gives one candidate pattern.

For example, consider the family

$$
\mathcal{F}=\{\,1^u 2^w 1^v 3^z \mid u,w,v,z\in\mathbb{Z}_{>0}\,\}.
$$

The superscript counts repetitions. For example, $2^w$ means $w$
consecutive entries of value $2$. Choosing block lengths $2,1,1,2$ gives

$$
1^2 2^1 1^1 3^2 \longleftrightarrow (1,1,2,1,3,3).
$$

Read each entry as the number of divisions by two after applying $3x+1$.
For odd terms greater than one, a single division makes the value rise
and two or more make it fall. The six entries therefore mean
**rise, rise, fall, rise, fall, fall**. The first two rises form one
run, and the last two falls form another.

Starting from $3367$, the actual odd terms are

$$
3367 \xrightarrow{1} 5051 \xrightarrow{1} 7577
\xrightarrow{2} 5683 \xrightarrow{1} 8525
\xrightarrow{3} 3197 \xrightarrow{3} 1199.
$$

Each arrow includes the $3x+1$ operation. Its label counts the divisions
that follow. For instance, $3\cdot7577+1=22732$, and dividing by two twice
gives $5683$. The six steps end at $1199$, so this segment does not close
back at $3367$.

### How the search limits relate to a family

```bash
python -m collatz_algebra.cli --search-cycles 200000000000 --cases-per-level 24 --depth 3 --seed 0
```

Let $k$ be the number of odd steps and $S$ the number of divisions by
two. Each entry contributes one odd step and as many divisions as its
value. For the four-block example:

$$
\begin{aligned}
k &= u+w+v+z,\\
S &= u+2w+v+3z,\\
k+S &= 2u+3w+2v+4z.
\end{aligned}
$$

The value of `--search-cycles` caps $k$ for each candidate. The length check uses a fixed lower bound of $186{,}265{,}759{,}595$ on $k+S$.
If the four-block family were searched with the command above, a pattern
within the ceiling and passing the length check would satisfy

$$
\begin{aligned}
u+w+v+z &\le 150{,}000{,}000{,}000,\\
2u+3w+2v+4z &\ge 186{,}265{,}759{,}595.
\end{aligned}
$$

The four-block family illustrates the counting. The implemented search
samples patterns with more runs, using the same rules for counting steps.
The odd-step ceiling limits which proposals are generated, and the fixed
period bound remains part of the sieve.

## Cycle equation

For an odd term $x_i$, let $a_i=\nu_2(3x_i+1)$ be the number of factors
of two in $3x_i+1$. The next odd term is

$$
x_{i+1}=\frac{3x_i+1}{2^{a_i}}.
$$

For the word $\mathbf{a}=(a_0,\ldots,a_{k-1})$, the total number of
divisions is $S=\sum_{i=0}^{k-1}a_i$. Composing the steps gives
the Böhm–Sontacchi equation:

$$
\begin{aligned}
T_{\mathbf{a}}(x)&=\frac{3^k x+A}{2^S},\\
A&=\sum_{j=0}^{k-1}3^{k-1-j}\,2^{\sum_{i=0}^{j-1}a_i}.
\end{aligned}
$$

The inner sum for $j=0$ is zero. At closure, $T_{\mathbf{a}}(x)=x$, so

$$
(2^S-3^k)x=A.
$$

Since $A$ is positive, a positive solution requires $2^S>3^k$.

## Lower bound for a nontrivial cycle

Every odd member $x_i$ of a nontrivial cycle must be at least $2^{71}$.
Otherwise its orbit would reach one by the convergence verification below
that threshold. [Barina's verification (2025)](https://doi.org/10.1007/s11227-025-07337-0)

Multiplying the odd-to-odd updates around the cycle gives

$$
2^S=\prod_{i=0}^{k-1}\left(3+\frac{1}{x_i}\right).
$$

Taking logarithms and using $\ln(1+t)<t$ for $t>0$ gives

$$
\log_2 3<\frac{S}{k}<\log_2 3+\frac{1}{3\cdot 2^{71}\ln 2}.
$$

This interval lies strictly between

$$
\frac{103768467013}{65470613321}
\qquad\text{and}\qquad
\frac{10439860591}{6586818670}.
$$

The cross products of these fractions differ by one, so any fraction
strictly between them has numerator and denominator at least the respective
sums. Therefore

$$
S\ge114{,}208{,}327{,}604,\qquad
k\ge72{,}057{,}431{,}991,\qquad
S+k\ge186{,}265{,}759{,}595.
$$

## Compressed words and exact verification

The verifier combines blocks by affine composition and computes repeated
blocks by binary exponentiation. It proves whether $D=2^S-3^k$ is positive
and divides $A$. If so, $x=A/D$ is a positive odd integer because $D$ and
$A$ are odd.

The divisibility check also proves that the intermediate steps are valid.
For any prefix with $S_j$ divisions, let $B_j$ be its affine numerator at
$x$. The full numerator is congruent to $3^{k-j}B_j$ modulo $2^{S_j}$.
Closure makes that numerator divisible by $2^S$, so the odd multiplier
implies $2^{S_j}\mid B_j$. Thus all intermediate results are integers.
Each intermediate value is odd because its next update has an even
numerator. The final value equals the initial odd value, so every listed
division count is exact. The verifier can prove closure without replaying
the trajectory. If the entire word repeats an affine map with positive multiplier, its
fixed points equal those of the base map. The verifier can therefore
decide a whole-word repetition from its base, keeping the original
step counts in the result. The closure proof uses directed intervals and
exact modular arithmetic on the compressed word.

### Exact rejection by interval

The verifier can also prove nonintegrality without constructing both
integer coefficients. It encloses the normalized map
$T(x)=\lambda x+\beta$ using directed rounding. When the bounds prove
$\lambda<1$, it encloses the unique solution $\beta/(1-\lambda)$.
An interval strictly between consecutive integers excludes any integer
solution. If the fast decimal enclosure is inconclusive, the verifier
refines a directed binary enclosure. It stores binary exponents
separately from significands so extreme affine scales do not force large
integer coefficients. It refines until it can reject or isolate the only
possible positive odd starting value.

The giant-word audit exercises a primitive word with $137{,}528{,}045{,}312$
odd steps. It passes the screening filters. The verifier places its
fixed point between consecutive integers, and a separate GMP/MPFR
calculation checks that the two integers give opposite signs in the
closure equation. Run both checks after installing the optional
dependency with `python -m unittest tests.test_giant_certificate -v`.

### Prove exact closure in pieces

Let $I$ be a certified interval for $A/D$ that contains exactly one positive
odd integer $x$, and let $w$ be an upper bound on its width. The residual is

$$
R=A-Dx,\qquad |R|\le Dw<2^S w
$$

when $w>0$. A zero-width interval containing $x$ already implies $R=0$.
The verifier derives an integer $b$ with $|R|<2^b$, then evaluates $R$
modulo successive powers of distinct primes. The compressed affine
composition computes each residue exactly. A nonzero residue rules out
the sole candidate $x$.

For zero residues, the moduli $m_i$ are pairwise coprime, so their product
divides $R$. The verifier tracks the lower bound

$$
B=\sum_i\lfloor\log_2 m_i\rfloor,
\qquad \prod_i m_i \ge 2^B.
$$

As soon as $B\ge b$, the only divisible integer in the residual bound
is zero. The proof needs neither the full residual nor the modulus
product in memory. The report records the candidate, the bound, the
number of zero checks, the last prime, and any nonzero witness.
`--modulus-bits` controls the target size of the prime powers.
A base prime itself is the smallest possible modulus.

With `--checkpoint-dir`, the verifier atomically saves local proof
state every 128 zero checks and at a decision. Rerunning the same search
with the same initial family proofs regenerates its candidates and resumes each saved modular proof. Treat
this directory as trusted local execution state. To revalidate a proof
from scratch, rerun with no checkpoint directory. The modulus schedule
is deterministic for a given word, residue bound, and modulus size.

## Modular certificates

The symbolic search combines the coefficients of consecutive blocks.
A block repeated $r$ times can be evaluated modulo a small integer using
$O(\log r)$ compositions. For a modulus $m$, an integer solution requires

$$
\gcd(2^S-3^k,m)\mid A.
$$

A failed check rules out the word. Passing leaves full divisibility and the
step-by-step counts open. The gap $S\ln 2-k\ln 3$ is a finite-precision
diagnostic.

### Periodic family certificates

Write the sampled word as $U d^n$ where $d^n$ is the last stored block
of $n$ odd steps with $d$ divisions each. The prefix $U$ may itself
contain giant repeats. For an odd modulus $m$ we can divide by powers
of two modulo $m$. Represent the prefix by its affine map $ax+b$.

A record in `collatz-affine-suffix-v1` contains the modulus,
`prefix_multiplier` $a$, `prefix_additive` $b$, `division_residue`
$r=d\bmod(m-1)$ and `repeat_residue` $s=n\bmod P$. Both original
parameters are positive, even when their residues are zero. Membership
requires the same prefix map and both residues. The prefix length and
internal arrangement can vary freely subject to that map.

Discovery uses a prime $m\ge5$ from a failed closure congruence.
Verification checks $2^{m-1}=3^{m-1}=1\pmod m$ explicitly. In particular
$d$ can be reduced to $r$. Write $T(x)=2^{-r}(3x+1)=hx+j$ modulo $m$.
If $h=1$, then $T^n(x)=x+nj$ and we take $P=m$. Otherwise take $P=m-1$.
For primes the latter follows from Fermat's little theorem and the
geometric sum. The checker verifies $T^P=(1,0)$ directly in both cases,
so a stored modulus never needs to be trusted as prime.

For $T^s(x)=cx+e$, the two required identities are

$$
ca\equiv1\pmod m,\qquad cb+e\not\equiv0\pmod m.
$$

The full map then sends every residue $x$ to $x+(cb+e)$, so it has no
fixed point. An integer cycle would give such a fixed point. This proves
exclusion for the entire class, including every positive lift of $n$ by
multiples of $P$. No assumption about the probability of closure enters
the proof.

For example, $U=(1,2,1)$ induces $34x+22$ modulo 47. The final step
$d=3$ induces $18x+6$. Taking $n=1$ gives $x+26$ modulo 47. The
corresponding record is

```json
{
  "modulus": 47,
  "division_residue": 3,
  "repeat_residue": 1,
  "prefix_multiplier": 34,
  "prefix_additive": 22
}
```

The individual steps with exponents 1, 2 and 3 have multipliers different
from 1 modulo 47, so adding 46 copies of any of these blocks preserves
its action. This proves the example for four independently varying lengths.

The generator uses the unnormalized affine triples from the modular
evaluator. The checker in `family_proof.py` independently computes
normalized maps using geometric sums. To compute $(h^n-1)/(h-1)$ modulo
$m$ for $h>1$, it reduces $h^n$ modulo $m(h-1)$ before exact division.
This avoids assuming $h-1$ is invertible. On a match the search also
checks the raw coefficients of the unsplit word for $D=0$ and $A\ne0$
modulo $m$. The normalized translation must agree exactly with the
certificate before the search skips evaluation.

## Monte Carlo search

The sampler uses patterns of the form

$$
1^{u_1}d_1^{w_1}\,1^{u_2}d_2^{w_2}\cdots 1^{u_r}d_r^{w_r},
\qquad u_i,w_i>0,\quad d_i\ge2.
$$

Each uphill run is followed by a downhill run, which can contain blocks
with different division counts.
The sampler chooses the run count from the necessary lower bound and the
available number of steps. Each uphill run needs at least one odd step,
and the downhill run that follows needs at least one more. Thus a pattern
with $k$ odd steps has at most $\lfloor k/2\rfloor$ uphill runs. The report
groups patterns by their uphill run count and largest downhill exponent.

### Check the step-count range

Let $r$ be the number of uphill runs and $m=2^{71}$ the lower bound on
cycle members. Hercher's Corollary 17 gives a necessary bound on the gap
$G=S\ln 2-k\ln 3$.

$$
0<G<\frac{97r}{162m}.
$$

The program encloses $\log_2 3$ between consecutive Farey fractions
$L=p_L/q_L$ and $R=p_R/q_R$ at the chosen odd-step ceiling $M$.
It verifies the enclosure with rational bounds on the logarithms.
The neighbors satisfy $p_Rq_L-p_Lq_R=1$ and $q_L+q_R>M$.
Therefore any $S/k>\log_2 3$ with $k\le M$ is at least $R$. Its
numerator and denominator have the unique representation

$$
(S,k)=b(p_R,q_R)-t(p_L,q_L),
\qquad b\ge 1,\quad t\ge 0.
$$

Every such pair has gap at least $p_R\ln 2-q_R\ln 3$, since the upper
fraction has positive gap and the lower fraction has negative gap. If a
certified lower bound on that minimum meets or exceeds the allowance even
for $\lfloor M/2\rfloor$ runs, the program reports `scope_excluded`.
Otherwise it samples coefficients $b,t$ subject to the odd-step ceiling
and the gap allowance. At $M=200{,}000{,}000{,}000$, the certified minimum
gap implies at least $3{,}543{,}773{,}083$ uphill runs.

### Use loaded proofs to guide sampling

Every certified family modulo $m$ requires $3^k=2^S\pmod m$.
The converse fails because the translation and the suffix residues
also matter. The sampler uses this necessary condition to choose
counts before constructing the compressed word. The test uses powers
reduced modulo $m-1$ in the exponents, justified by the two identities
checked when the store was loaded.

With guidance enabled and a nonempty snapshot, the pseudorandom stream
is seeded with the string representation of the pair (user seed, number
of distinct loaded proofs). The sampler keeps its first count pair with
probability $1/8$ regardless of residues. Otherwise it prefers the first
pair for which equality fails for every loaded modulus up to 97. It
draws at most eight pairs, using the last one unconditionally if needed.
Each mutation draws from the same parent. Rearrangements that preserve
counts are unchanged.

The cutoff and draw budget control sampling cost only. No count redraw
certifies a rejection or consumes an additional proposal attempt. The
full family test remains mandatory for every new proposal when the
store is active, including proofs above the sampling cutoff.

### Build around a valley

For a downhill run of length $w$ with division count $d$, let
$B=2^d-3$. At the odd term $x$ where the run ends, the inverse updates
require $Bx\equiv 1\pmod{3^w}$. To start an uphill run, the same term
must satisfy $x\equiv 3\pmod 4$. The generator combines these conditions
by the Chinese remainder theorem. It picks an odd representative above the
verified convergence range and follows at least 12 actual odd-to-odd
steps, ending at another valley. Then it assigns the remaining steps
and divisions to the rest of the pattern. Variations preserve the
checked prefix and the incoming downhill run. Some proposals have no
anchor, so this construction does not constrain the entire search.

### Represent large run counts

The default sampler stores high run counts as repeated motifs made of
short runs. It varies the length and order of the motif groups and
preserves the valley anchor. The exact and modular affine evaluators
compose the repeated blocks directly. The `--independent-runs` option
samples individual step exponents without an anchor. After choosing the
number of rising and falling steps, it distributes the steps among the runs
and distributes the extra divisions among all falling steps. This gives
arbitrary downhill exponents and changes of exponent within a run.

For a repeated motif of $p$ odd steps and $q$ divisions, each phase from
one copy to the next obeys an affine map with multiplier $3^p/2^q$.
If $3^p>2^q$, the phase values grow geometrically. If $3^p<2^q$, they grow
geometrically backwards once the additive coefficient is sufficiently
small relative to the minimum cycle member. The reciprocal sum of each
phase can then be bounded by a geometric series independently of the
number of copies. The program uses that bound to reject repeated
patterns when it proves the gap is too large. Remaining candidates
still go to exact affine closure.

### Reject using local congruences

At each valley, the verifier combines the incoming downhill congruence
with the integrality condition from up to 128 forward odd steps.
It may use only a prefix of the incoming divisibility constraint to
keep the arithmetic small. The least compatible integer at or above $m$
gives a lower bound $m_i$ on that valley's value.

Along a rising run, values grow by at least $3/2$. Along a falling run
traversed backwards, values grow by at least $5/4$, since
$(4y-1)/3\ge 5y/4$ for $y\ge4$. Summing reciprocals of the members on the
two sides of each valley gives

$$
G=\sum_j\ln\left(1+\frac{1}{3x_j}\right)
<\frac{8}{3}\sum_i\frac{1}{m_i}.
$$

The program compares an exact rational lower bound on $G$ to an
upwards-rounded bound on the right. If neither this inequality, the
global run bound, nor the modular checks rejects the pattern, the program
checks full affine closure with directed intervals and, if needed, a modular proof.

### Score and refinement

The report tracks the smallest positive margin

$$
\delta=\frac{S\ln 2-k\ln 3}{k}.
$$

Comparing $S/k$ as fractions orders these margins without cancellation.
The smallest possible ratio at this ceiling is $R$. Reaching it says nothing
about integrality. Other ratios can still be relevant.

### Mutating counts and choosing parents

After the first level, every third slot (including the first) samples a
fresh pattern. Other slots choose a parent uniformly from the preceding
elite if available. For compressed parents, two thirds of variation attempts
propose new counts. Recover $b=S q_L-k p_L$ using the determinant identity.
Choose a nonempty band $[2^i,2^{i+1}-1]$ below $b$ uniformly, then draw
$b'$ uniformly from that band restricted to $[1,b-1]$. Set

$$
t'=\max(0,\lceil (b' q_R-M)/q_L\rceil).
$$

For fixed $b'$ this is the smallest allowed $t'$ and gives the largest
$k'$. It minimizes the ratio because $S'/k'=p_L/q_L+b'/(k'q_L)$.
If there is no smaller index, the length is below the minimum, or the
ratio fails to improve, draw from the original count window. The sampler
checks the feasible run range with both sides of the anchor fixed. It
scales the parent's run count in proportion to length and clamps it to
that range. If the range is empty it varies the structure at the original
counts. Other variations can permute groups or rebuild runs at fixed counts.

The parent ranking prefers fewer failed modular checks, then smaller
positive $S/k$ margins, then a larger packed gap upper bound. Equal keys
keep insertion order. Checks depend on the prime limit and there may be
no applicable primes. This ranking can select rejected patterns as parents.
Only certificates and exact arithmetic determine the outcome. The
[policy comparisons](benchmarks/README.md) describe the selection tests.

Pool the previous elite with the current level and take at most one
representative per reduced ratio. Keep the two highest-ranked distinct
ratios, then prefer current candidates for the other two seats. Fill
vacancies from the pool if possible. The best margin in the report is
tracked separately, so it survives a change of parents.

### Exact verification of compressed candidates

A long contracting prefix can put the original fixed point at an enormous
scale. For a prefix of $j$ steps and $S_j$ divisions the centered change
in bits is $(jS-kS_j)/k$. Before exact verification the search inspects
this quantity at run and packed group boundaries. For a drop exceeding
300 bits it rotates to the lowest such boundary. The threshold only
chooses a starting point. It never discards a pattern. Drift at copy
boundaries is linear, so this scan uses no expanded repetitions.

A cyclic shift of a closed integer orbit gives a closed orbit for the
shifted word, and the inverse shift gives the converse. The modular sieve
and the stored pattern use the original order. Within `exact_verification`,
`rotation_odd_steps` records the left shift and any starting value or
interval refers to that shifted word.

The report records the counts by outcome and family, the best-scoring
candidate at each level, and the parent of each variation. Each entry in
`runs` lists the uphill length, divisions per downhill step, and downhill
length in that order. A fourth entry, when present, lists additional
downhill blocks as exponent and length pairs. The `packed_runs` groups are inserted immediately
after the anchor's prefix. Each group has a `copies` field and a list of
runs that form one copy. The `anchor` records the starting term and how
many initial runs were checked at generation. A completed search reports
each pattern as rejected or confirmed.

## References

- Böhm and Sontacchi, *On the existence of cycles of given length in integer
  sequences like x_n → x_n/2 or 3x_n+1* (1978). Exponent words and the closure
  equation.
- Lagarias, *The 3x+1 problem and its generalizations* (1985). Equivalent maps,
  2-adic conjugacy, and cycle obstructions. [DOI](https://doi.org/10.1080/00029890.1985.11971628)
- Lagarias (ed.), *The Ultimate Challenge: The 3x+1 Problem* (2010). Surveys
  and bibliography on the Collatz problem.
- Eliahou, *The 3x+1 problem: new lower bounds on nontrivial cycle lengths*
  (1993). Diophantine approximation of the logarithmic gap. [DOI](https://doi.org/10.1016/0166-218X(93)90152-U)
- Simons and de Weger, *Theoretical and computational bounds for m-cycles of
  the 3n+1 problem* (2005). Bounds based on blocks of minima and maxima. [DOI](https://doi.org/10.4064/aa117-1-3)
- Hercher, *There are no Collatz m-Cycles with m ≤ 91* (2023).
  The search uses Corollary 17. [Paper](https://arxiv.org/abs/2201.00406) ·
  [Formalization of Corollary 17](https://github.com/PhilNorfleet/Hercher2023_lean/blob/HEAD/Collatz/Bridge.lean)
- Wirsching, *The Dynamical System Generated by the 3n+1 Function* (1998).
  Parity words and their 2-adic interpretation. [DOI](https://doi.org/10.1007/BFb0095985)
- Kontorovich and Lagarias, *Stochastic models for the 3x+1 and 5x+1
  problems*. Probabilistic models for orbit behavior. [arXiv:0910.1944](https://arxiv.org/abs/0910.1944)
- Tao, *Almost all orbits of the Collatz map attain almost bounded values*
  (2022). A result on almost all orbits. [arXiv:1909.03562](https://arxiv.org/abs/1909.03562)
- Steiner, *A theorem on the Syracuse problem* (1977), Proceedings of the
  Seventh Manitoba Conference on Numerical Mathematics and Computing,
  pp. 553–559. Exclusion of nontrivial positive cycles with one local minimum.
