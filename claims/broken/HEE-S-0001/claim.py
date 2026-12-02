from hee.primitives.sequences import IntSet


def domain(A: IntSet) -> bool:
    return A.size >= 2


def check(A: IntSet) -> bool:
    return A.sumset_size <= A.diffset_size
