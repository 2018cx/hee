from hee.primitives.integers import IntTuple

FORMALIZER = "Leonhard Euler (1769)"
HISTORICAL = True


def domain(x: IntTuple) -> bool:
    if len(x.items) != 5:
        return False
    a, b, c, d, e = x.items
    return 1 <= a <= b <= c <= d < e


def check(x: IntTuple) -> bool:
    a, b, c, d, e = x.items
    return a**5 + b**5 + c**5 + d**5 != e**5
