from hee.primitives.sequences import IntSet


def domain(A: IntSet) -> bool:
    s = A.min_val + A.max_val
    elems = set(A.elements)
    return A.size >= 2 and all((s - x) in elems for x in elems)


def check(A: IntSet) -> bool:
    return A.sumset_size <= A.diffset_size
