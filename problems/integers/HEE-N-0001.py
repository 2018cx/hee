"""Every odd composite integer is the sum of a prime and twice a positive square.

Goldbach's "other" conjecture, from a 1752 letter to Euler. Refuted by Moritz A. Stern and students
(1856), who found the counterexamples 5777 and 5993.
"""

from hee.primitives.integers import PosInt, is_prime, isqrt

PROPOSER = "Christian Goldbach (1752)"
HISTORICAL = True


def domain(n: PosInt) -> bool:
    return n.val >= 9 and n.val % 2 == 1 and not is_prime(n.val)


def check(n: PosInt) -> bool:
    return any(is_prime(n.val - 2 * k * k) for k in range(1, isqrt(n.val // 2) + 1))
