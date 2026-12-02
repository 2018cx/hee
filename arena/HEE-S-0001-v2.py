"""Every centrally symmetric finite integer set satisfies |A + A| <= |A - A|."""

from hee.primitives.sequences import IntSet

PROPOSER = "@carol-patch"
OPENED_AT = "2026-11-28T16:00:00Z"


def domain(A: IntSet) -> bool:
    s = A.min_val + A.max_val
    elems = set(A.elements)
    return A.size >= 2 and all((s - x) in elems for x in elems)


def check(A: IntSet) -> bool:
    return A.sumset_size <= A.diffset_size
