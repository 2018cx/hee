"""Every finite set of integers satisfies |A + A| <= |A - A|."""

from hee.primitives.sequences import IntSet

PROPOSER = "@euler-fan"
OPENED_AT = "2026-11-27T00:00:00Z"


def domain(A: IntSet) -> bool:
    return A.size >= 2


def check(A: IntSet) -> bool:
    return A.sumset_size <= A.diffset_size
