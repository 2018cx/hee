from itertools import combinations

from hee.primitives.programs import Input

FORMALIZER = "@2018cx"
HARNESS = "dot"
MODEL = "undisclosed"
CLAIM = "exists"


def domain(x: Input) -> bool:
    return not x.text and x.n <= 16 and all(0 <= row < 65536 for row in x.ints)


def _ordered_words(rows):
    for route in range(5):
        for address in range(16):
            word = 0
            for tick in range(16):
                if route == 0:
                    r, c = tick, address
                else:
                    stride = route - 1
                    r, c = (address + stride * tick) % 16, (tick + stride) % 16
                word |= ((rows[r] >> c) & 1) << tick
            yield word
            yield (word >> 8) | ((word & 255) << 8)


def check(x: Input) -> bool:
    if not domain(x):
        return False
    return all(bin(a ^ b).count("1") >= 5 for a, b in combinations(_ordered_words(x.ints + (0,) * (16 - x.n)), 2))
