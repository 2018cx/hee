"""No cuboid with integer edges has all three face diagonals and its space diagonal integral.

The perfect cuboid problem, open since the study of Euler bricks in the 18th century.
"""

from hee.primitives.integers import IntTuple, is_square

PROPOSER = "Classical open problem"
HISTORICAL = True


def domain(x: IntTuple) -> bool:
    if len(x.items) != 3:
        return False
    a, b, c = x.items
    return 1 <= a <= b <= c


def check(x: IntTuple) -> bool:
    a, b, c = x.items
    return not (
        is_square(a * a + b * b)
        and is_square(b * b + c * c)
        and is_square(a * a + c * c)
        and is_square(a * a + b * b + c * c)
    )
