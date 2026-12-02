"""Every symmetric {0, 1} matrix of order n >= 2 satisfies |det(A)| <= n - 1."""

from hee.primitives.matrices import IntMatrix

PROPOSER = "@hadamard-hunter"
OPENED_AT = "2026-11-29T02:00:00Z"


def domain(A: IntMatrix) -> bool:
    return A.is_symmetric and A.is_zero_one and A.n >= 2


def check(A: IntMatrix) -> bool:
    return A.det * A.det <= (A.n - 1) * (A.n - 1)
