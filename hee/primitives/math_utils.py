"""Deterministic pure-Python exact linear algebra & symmetric Jacobi eigensolver."""

from __future__ import annotations

import math
from fractions import Fraction
from typing import List, Sequence


def jacobi_eigenvalues_symmetric(matrix: Sequence[Sequence[float]], tol: float = 1e-13, max_sweeps: int = 80) -> List[float]:
    """Compute all real eigenvalues of a real symmetric matrix (sorted descending).

    Pure standard-library cyclic Jacobi method: deterministic, fast for n <= 50,
    and accurate to ~1e-13 with zero external C/Fortran dependencies.
    """
    n = len(matrix)
    if n == 0:
        return []
    if n == 1:
        return [float(matrix[0][0])]

    a = [[float(matrix[i][j]) for j in range(n)] for i in range(n)]

    for _ in range(max_sweeps):
        max_off = 0.0
        for i in range(n - 1):
            row = a[i]
            for j in range(i + 1, n):
                val = abs(row[j])
                if val > max_off:
                    max_off = val
        if max_off < tol:
            break

        for p in range(n - 1):
            for q in range(p + 1, n):
                apq = a[p][q]
                if abs(apq) < tol:
                    continue
                app = a[p][p]
                aqq = a[q][q]
                tau = (aqq - app) / (2.0 * apq)
                if tau >= 0.0:
                    t = 1.0 / (tau + math.hypot(1.0, tau))
                else:
                    t = -1.0 / (-tau + math.hypot(1.0, tau))
                c = 1.0 / math.hypot(1.0, t)
                s = t * c

                a[p][p] = app - t * apq
                a[q][q] = aqq + t * apq
                a[p][q] = 0.0
                a[q][p] = 0.0

                for k in range(n):
                    if k != p and k != q:
                        akp = a[k][p]
                        akq = a[k][q]
                        new_kp = c * akp - s * akq
                        new_kq = s * akp + c * akq
                        a[k][p] = new_kp
                        a[p][k] = new_kp
                        a[k][q] = new_kq
                        a[q][k] = new_kq

    eigs = [a[i][i] for i in range(n)]
    eigs.sort(reverse=True)
    return eigs


def bareiss_det_int(matrix: Sequence[Sequence[int]]) -> int:
    """Exact integer determinant via fraction-free Bareiss algorithm."""
    n = len(matrix)
    if n == 0:
        return 1
    m = [[int(matrix[i][j]) for j in range(n)] for i in range(n)]
    sign = 1
    prev_pivot = 1

    for k in range(n - 1):
        if m[k][k] == 0:
            swap_row = -1
            for r in range(k + 1, n):
                if m[r][k] != 0:
                    swap_row = r
                    break
            if swap_row == -1:
                return 0
            m[k], m[swap_row] = m[swap_row], m[k]
            sign = -sign

        pivot = m[k][k]
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                m[i][j] = (m[i][j] * pivot - m[i][k] * m[k][j]) // prev_pivot
            m[i][k] = 0
        prev_pivot = pivot

    return sign * m[n - 1][n - 1]


def exact_rank_int(matrix: Sequence[Sequence[int]]) -> int:
    """Exact matrix rank over Q using Fraction Gaussian elimination."""
    rows = len(matrix)
    if rows == 0:
        return 0
    cols = len(matrix[0])
    mat = [[Fraction(int(matrix[r][c])) for c in range(cols)] for r in range(rows)]
    rank = 0
    for c in range(cols):
        pivot = -1
        for r in range(rank, rows):
            if mat[r][c] != 0:
                pivot = r
                break
        if pivot == -1:
            continue
        mat[rank], mat[pivot] = mat[pivot], mat[rank]
        piv_val = mat[rank][c]
        for j in range(c, cols):
            mat[rank][j] /= piv_val
        for r in range(rows):
            if r != rank and mat[r][c] != 0:
                factor = mat[r][c]
                for j in range(c, cols):
                    mat[r][j] -= factor * mat[rank][j]
        rank += 1
        if rank == rows:
            break
    return rank
