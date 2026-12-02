"""Elementary number theory & Diophantine tuple primitives (zero jargon, instant intuition)."""

from __future__ import annotations

import math
import random
from typing import Any, Dict, Iterable, List, Sequence, Tuple

MAX_INT_VALUE = 10**9
MAX_TUPLE_LEN = 12


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    r = math.isqrt(n)
    f = 5
    while f <= r:
        if n % f == 0 or n % (f + 2) == 0:
            return False
        f += 6
    return True


def is_square(n: int) -> bool:
    if n < 0:
        return False
    r = math.isqrt(n)
    return r * r == n


def isqrt(n: int) -> int:
    return math.isqrt(n)


class PosInt:
    """Single positive integer witness `n` (1 <= n <= 10^9)."""

    def __init__(self, val: int) -> None:
        if not isinstance(val, int) or isinstance(val, bool):
            raise ValueError("PosInt 'val' must be an integer.")
        if val < 1 or val > MAX_INT_VALUE:
            raise ValueError(f"PosInt 'val' must be in [1, {MAX_INT_VALUE}], got {val}.")
        self._val = val

    @classmethod
    def from_json(cls, data: Dict[str, Any]) -> "PosInt":
        if not isinstance(data, dict) or "val" not in data:
            raise ValueError("PosInt JSON witness must be {'val': <int>}.")
        return cls(data["val"])

    def to_json(self) -> Dict[str, Any]:
        return {"val": self._val}

    def witness_complexity(self) -> Tuple[int, int]:
        return (self._val, 1)

    @property
    def val(self) -> int:
        return self._val


class IntTuple:
    """Tuple of positive integers `(a_1, ..., a_k)` for Diophantine conjectures."""

    def __init__(self, values: Sequence[int]) -> None:
        if not isinstance(values, (list, tuple)) or len(values) < 2 or len(values) > MAX_TUPLE_LEN:
            raise ValueError(f"IntTuple length must be in [2, {MAX_TUPLE_LEN}].")
        clean: List[int] = []
        for x in values:
            if not isinstance(x, int) or isinstance(x, bool):
                raise ValueError(f"Tuple elements must be integers, got {x!r}.")
            if x < 1 or x > MAX_INT_VALUE:
                raise ValueError(f"Tuple element {x} outside [1, {MAX_INT_VALUE}].")
            clean.append(x)
        self._values = tuple(clean)

    @classmethod
    def from_json(cls, data: Dict[str, Any]) -> "IntTuple":
        if not isinstance(data, dict) or "values" not in data:
            raise ValueError("IntTuple JSON witness must be {'values': [a, b, ...]}.")
        return cls(data["values"])

    def to_json(self) -> Dict[str, Any]:
        return {"values": list(self._values)}

    def witness_complexity(self) -> Tuple[int, int]:
        return (max(self._values), sum(self._values))

    @property
    def items(self) -> Tuple[int, ...]:
        return self._values

    def values(self, expected_len: int) -> Tuple[int, ...]:
        if len(self._values) != expected_len:
            raise ValueError(f"Expected {expected_len}-tuple, got {len(self._values)}-tuple.")
        return self._values


def house_gate_posints(seed: int = 202612) -> List[Tuple[str, PosInt]]:
    """Pre-check integers up to n = 1000 (catches trivial mistakes, leaves deep counterexamples like 5777 open!)."""
    samples: List[Tuple[str, PosInt]] = []
    for n in range(2, 1001):
        samples.append(("small_exhaustive", PosInt(n)))
    return samples


def mutate_posint(x: PosInt, rng: random.Random) -> PosInt:
    step = rng.choice([-6, -4, -2, 2, 4, 6, 12, 30, 100])
    cand = max(2, min(MAX_INT_VALUE, x.val + step))
    return PosInt(cand)


def house_gate_tuples(seed: int = 202612) -> List[Tuple[str, IntTuple]]:
    """Pre-check small integer tuples of lengths 3, 4, 5."""
    rng = random.Random(seed)
    samples: List[Tuple[str, IntTuple]] = []
    for k in (3, 4, 5):
        for base in range(1, 16):
            t = [base + i for i in range(k)]
            samples.append(("consecutive", IntTuple(t)))
        for _ in range(120):
            vals = sorted(rng.randint(1, 25) for _ in range(k - 1))
            vals.append(vals[-1] + rng.randint(1, 10))
            samples.append(("random_small", IntTuple(vals)))
    return samples


def mutate_tuple(t: IntTuple, rng: random.Random) -> IntTuple:
    vals = list(t.items)
    idx = rng.randrange(len(vals))
    vals[idx] = max(1, min(MAX_INT_VALUE, vals[idx] + rng.choice([-3, -2, -1, 1, 2, 3, 5])))
    return IntTuple(vals)
