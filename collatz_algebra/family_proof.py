"""Check infinite families of words U d^n with integer modular arithmetic.

This module does not import the sieve, its affine evaluator or the sampler.
"""

from dataclasses import dataclass
from functools import lru_cache

from .grammar import Concat, Repeat, Step, Word


def _power(a: int, b: int, n: int, m: int) -> tuple[int, int]:
    """Iterate ax+b by a geometric sum, even for noninvertible a-1."""
    if a == 1:
        return 1, b * n % m
    # Reduce the numerator before exact division, preserving the quotient mod m.
    value = pow(a, n, m * (a - 1))
    return value % m, (value - 1) // (a - 1) * b % m


def normalized(word: Word, m: int) -> tuple[int, int]:
    """Compute the prefix map independently, without expanding copies."""
    if isinstance(word, Step):
        inverse = pow(2, -word.divisions, m)
        return 3 * inverse % m, inverse
    if isinstance(word, Repeat):
        return _power(*normalized(word.word, m), word.times, m)
    a, b = 1, 0
    for part in word.parts:
        c, d = normalized(part, m)
        a, b = c * a % m, (c * b + d) % m
    return a, b


@lru_cache(maxsize=4096)
def suffix_period(m: int, division: int) -> int:
    # Discovered moduli are prime. Check the actual identities, so no
    # primality assumption about a value read from disk is needed.
    if m < 5 or m % 2 == 0 or pow(2, m - 1, m) != 1 or pow(3, m - 1, m) != 1:
        raise ValueError("Invalid family modulus")
    inverse = pow(2, -division, m)
    a = 3 * inverse % m
    period = m if a == 1 else m - 1
    if _power(a, inverse, period, m) != (1, 0):
        raise ValueError("Unverified affine period")
    return period


@dataclass(frozen=True, order=True)
class FamilyProof:
    modulus: int
    division_residue: int
    repeat_residue: int
    prefix_multiplier: int
    prefix_additive: int

    def verify(self) -> int:
        """Return the proven nonzero translation or reject the certificate."""
        m, d, n = self.modulus, self.division_residue, self.repeat_residue
        a, b = self.prefix_multiplier, self.prefix_additive
        if any(type(x) is not int for x in (m, d, n, a, b)):
            raise ValueError("Family fields must be integers")
        if not (0 <= d < m - 1 and 0 <= n < suffix_period(m, d)
                and 0 < a < m and 0 <= b < m):
            raise ValueError("Invalid family residues")
        inverse = pow(2, -d, m)
        c, e = _power(3 * inverse % m, inverse, n, m)
        shift = (c * b + e) % m
        if c * a % m != 1 or shift == 0:
            raise ValueError("Family does not prove a nonzero translation")
        return shift


def split_suffix(word: Word) -> tuple[Word, int, int]:
    """Separate the last compressed step block of a search word."""
    parts = []
    while isinstance(word, Concat):
        parts.extend(word.parts[:-1])
        word = word.parts[-1]
    if not parts or not isinstance(word, Repeat) or not isinstance(word.word, Step):
        raise ValueError("Expected a search word ending in a repeated step")
    return Concat(tuple(parts)), word.word.divisions, word.times
