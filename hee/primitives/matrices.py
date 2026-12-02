"""Exact integer matrix primitives and HouseGate generator."""

from __future__ import annotations

from functools import cached_property
import random
from typing import Any, Dict, List, Sequence, Tuple

from hee.primitives.math_utils import bareiss_det_int, exact_rank_int, jacobi_eigenvalues_symmetric

MAX_MATRIX_DIM = 12
MAX_ENTRY_ABS = 25


class IntMatrix:
    """Immutable square integer matrix with exact algebraic & spectral invariants."""

    def __init__(self, rows: Sequence[Sequence[int]]) -> None:
        if not isinstance(rows, (list, tuple)) or len(rows) < 2 or len(rows) > MAX_MATRIX_DIM:
            raise ValueError(f"Matrix dimension must satisfy 2 <= n <= {MAX_MATRIX_DIM}.")
        n = len(rows)
        clean: List[Tuple[int, ...]] = []
        for r in rows:
            if not isinstance(r, (list, tuple)) or len(r) != n:
                raise ValueError("Matrix must be square.")
            row_vals: List[int] = []
            for val in r:
                if not isinstance(val, int) or isinstance(val, bool):
                    raise ValueError(f"Matrix entries must be exact integers, got {val!r}.")
                if abs(val) > MAX_ENTRY_ABS:
                    raise ValueError(f"Matrix entry {val} exceeds |entry| <= {MAX_ENTRY_ABS}.")
                row_vals.append(val)
            clean.append(tuple(row_vals))
        self._n = n
        self._rows = tuple(clean)

    @classmethod
    def from_json(cls, data: Dict[str, Any]) -> "IntMatrix":
        if not isinstance(data, dict) or "rows" not in data:
            raise ValueError("IntMatrix JSON witness must contain 'rows'.")
        return cls(data["rows"])

    def to_json(self) -> Dict[str, Any]:
        return {"rows": [list(r) for r in self._rows]}

    def witness_complexity(self) -> Tuple[int, int]:
        l1 = sum(abs(x) for r in self._rows for x in r)
        return (self._n, l1)

    @property
    def n(self) -> int:
        return self._n

    @property
    def rows(self) -> Tuple[Tuple[int, ...], ...]:
        return self._rows

    @cached_property
    def trace(self) -> int:
        return sum(self._rows[i][i] for i in range(self._n))

    @cached_property
    def det(self) -> int:
        return bareiss_det_int(self._rows)

    @cached_property
    def rank(self) -> int:
        return exact_rank_int(self._rows)

    @cached_property
    def frobenius_sq(self) -> int:
        return sum(x * x for r in self._rows for x in r)

    @cached_property
    def max_abs_entry(self) -> int:
        return max(abs(x) for r in self._rows for x in r)

    @cached_property
    def is_symmetric(self) -> bool:
        for i in range(self._n):
            for j in range(i + 1, self._n):
                if self._rows[i][j] != self._rows[j][i]:
                    return False
        return True

    @cached_property
    def is_zero_one(self) -> bool:
        return all(x in (0, 1) for r in self._rows for x in r)

    @cached_property
    def is_pm_one(self) -> bool:
        return all(x in (-1, 1) for r in self._rows for x in r)

    @cached_property
    def symmetric_eigenvalues(self) -> Tuple[float, ...]:
        if not self.is_symmetric:
            raise ValueError("symmetric_eigenvalues requires a symmetric matrix.")
        return tuple(jacobi_eigenvalues_symmetric(self._rows))

    @cached_property
    def is_psd(self) -> bool:
        if not self.is_symmetric:
            return False
        return self.symmetric_eigenvalues[-1] >= -1e-9

    def matmul(self, other: "IntMatrix") -> List[List[int]]:
        n = self._n
        return [
            [sum(self._rows[i][k] * other._rows[k][j] for k in range(n)) for j in range(n)]
            for i in range(n)
        ]

    @cached_property
    def trace_sq_matrix(self) -> int:
        """Exact Tr(A^2)."""
        n = self._n
        return sum(self._rows[i][j] * self._rows[j][i] for i in range(n) for j in range(n))

    @cached_property
    def trace_cube_matrix(self) -> int:
        """Exact Tr(A^3)."""
        a2 = self.matmul(self)
        n = self._n
        return sum(a2[i][j] * self._rows[j][i] for i in range(n) for j in range(n))


def house_gate_samples(seed: int = 202612) -> List[Tuple[str, IntMatrix]]:
    rng = random.Random(seed)
    samples: List[Tuple[str, IntMatrix]] = []

    for n in range(2, 6):
        # Identity & all-ones
        samples.append(("structured", IntMatrix([[1 if i == j else 0 for j in range(n)] for i in range(n)])))
        samples.append(("structured", IntMatrix([[1 for _ in range(n)] for _ in range(n)])))

        # Symmetric {0, 1}
        for _ in range(35):
            m = [[0] * n for _ in range(n)]
            for i in range(n):
                m[i][i] = rng.choice([0, 1])
                for j in range(i + 1, n):
                    v = rng.choice([0, 1])
                    m[i][j] = m[j][i] = v
            samples.append(("sym_01", IntMatrix(m)))

        # Symmetric {-1, +1}
        for _ in range(35):
            m = [[1] * n for _ in range(n)]
            for i in range(n):
                m[i][i] = rng.choice([-1, 1])
                for j in range(i + 1, n):
                    v = rng.choice([-1, 1])
                    m[i][j] = m[j][i] = v
            samples.append(("sym_pm1", IntMatrix(m)))

        # PSD Gram matrices B^T B with small entries
        for _ in range(30):
            b = [[rng.randint(-2, 2) for _ in range(n)] for _ in range(n)]
            gram = [[sum(b[k][i] * b[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
            if all(abs(x) <= MAX_ENTRY_ABS for row in gram for x in row):
                samples.append(("psd_gram", IntMatrix(gram)))

        # General small integer matrices
        for _ in range(30):
            m = [[rng.randint(-3, 3) for _ in range(n)] for _ in range(n)]
            samples.append(("general_int", IntMatrix(m)))

    return samples


def mutate_matrix(mat: IntMatrix, rng: random.Random) -> IntMatrix:
    n = mat.n
    is_sym = mat.is_symmetric
    is_01 = mat.is_zero_one
    is_pm1 = mat.is_pm_one

    if rng.random() < 0.18 and 2 <= n < 8:
        new_n = n + 1 if rng.random() < 0.7 else max(2, n - 1)
        if new_n > n:
            palette = [0, 1] if is_01 else ([-1, 1] if is_pm1 else [-1, 0, 1])
            rows = [list(r) + [0] for r in mat.rows] + [[0] * new_n]
            rows[n][n] = rng.choice(palette)
            for k in range(n):
                v = rng.choice(palette)
                rows[k][n] = v
                rows[n][k] = v if is_sym else rng.choice(palette)
            return IntMatrix(rows)
        else:
            return IntMatrix([r[:new_n] for r in mat.rows[:new_n]])

    rows = [list(r) for r in mat.rows]
    i = rng.randrange(n)
    j = rng.randrange(n)
    if is_01:
        new_val = 1 - rows[i][j]
    elif is_pm1:
        new_val = -rows[i][j]
    else:
        delta = rng.choice([-2, -1, 1, 2])
        new_val = max(-MAX_ENTRY_ABS, min(MAX_ENTRY_ABS, rows[i][j] + delta))
    rows[i][j] = new_val
    if is_sym and i != j:
        rows[j][i] = new_val
    return IntMatrix(rows)
