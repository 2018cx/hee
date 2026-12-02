"""Every finite integer set of size k >= 2 satisfies 3 * E(A) <= 2 * k^3 + k."""

from hee.primitives.sequences import IntSet

PROPOSER = "@comb-core"
OPENED_AT = "2026-11-27T18:00:00Z"


def domain(A: IntSet) -> bool:
    return A.size >= 2


def check(A: IntSet) -> bool:
    k = A.size
    return 3 * A.additive_energy <= 2 * (k ** 3) + k
