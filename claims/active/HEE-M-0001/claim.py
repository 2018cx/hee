from hee.primitives.matrices import IntMatrix


def domain(A: IntMatrix) -> bool:
    return A.is_symmetric and A.is_zero_one and A.n >= 2


def check(A: IntMatrix) -> bool:
    return A.det * A.det <= (A.n - 1) * (A.n - 1)
