"""Finite point sets in the plane with exact rational coordinates.

The input `x` is `{"points": [[x, y], ...]}`: 1 to 64 distinct points, each coordinate an integer or a fraction
written as a string ("3/7"), with numerator and denominator at most 10^6 in absolute value. Every invariant is
computed exactly (no floating point), which suits constructions such as the Heilbronn triangle problem, distinct
and repeated distances, no-three-in-line, and points in convex position.
"""

from __future__ import annotations

from fractions import Fraction
from functools import cached_property
from itertools import combinations
import math
import random
import re
from typing import Any, Dict, List, Sequence, Tuple

MAX_POINTS = 64
MAX_PART = 10**6
_FRAC_RE = re.compile(r"^\s*(-?\d+)\s*(?:/\s*(\d+))?\s*$")


def _coord(v: Any) -> Fraction:
    if isinstance(v, bool):
        raise ValueError("Coordinates must be integers or fractions like \"3/7\".")
    if isinstance(v, int):
        f = Fraction(v)
    elif isinstance(v, str) and _FRAC_RE.match(v):
        num, den = _FRAC_RE.match(v).groups()  # type: ignore[union-attr]
        if den is not None and int(den) == 0:
            raise ValueError("Zero denominator.")
        f = Fraction(int(num), int(den or 1))
    else:
        raise ValueError(f"Coordinates must be integers or fractions like \"3/7\", got {v!r}.")
    if abs(f.numerator) > MAX_PART or f.denominator > MAX_PART:
        raise ValueError(f"Coordinate {v!r} exceeds the bound {MAX_PART} on numerator or denominator.")
    return f


def _fmt(f: Fraction) -> Any:
    return f.numerator if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


class PointSet:
    """Immutable set of distinct points in Q^2."""

    def __init__(self, points: Sequence[Sequence[Any]]) -> None:
        if not isinstance(points, (list, tuple)) or not 1 <= len(points) <= MAX_POINTS:
            raise ValueError(f"PointSet needs 1 to {MAX_POINTS} points.")
        pts: List[Tuple[Fraction, Fraction]] = []
        for p in points:
            if not isinstance(p, (list, tuple)) or len(p) != 2:
                raise ValueError(f"Each point must be [x, y], got {p!r}.")
            pts.append((_coord(p[0]), _coord(p[1])))
        if len(set(pts)) != len(pts):
            raise ValueError("Points must be distinct.")
        self._pts = tuple(sorted(pts))
        # Scale to a common denominator so every invariant runs on integers.
        scale = 1
        for x, y in self._pts:
            scale = scale * x.denominator // math.gcd(scale, x.denominator)
            scale = scale * y.denominator // math.gcd(scale, y.denominator)
        self._scale = scale
        self._ip = tuple((int(x * scale), int(y * scale)) for x, y in self._pts)

    @classmethod
    def from_json(cls, data: Dict[str, Any]) -> "PointSet":
        if not isinstance(data, dict) or "points" not in data:
            raise ValueError('PointSet solution JSON must be {"points": [[x, y], ...]}.')
        return cls(data["points"])

    def to_json(self) -> Dict[str, Any]:
        return {"points": [[_fmt(x), _fmt(y)] for x, y in self._pts]}

    def complexity(self) -> Tuple[int, int]:
        return (len(self._pts), self._scale)

    # ------------------------------------------------------------------ basics
    @property
    def n(self) -> int:
        return len(self._pts)

    @property
    def points(self) -> Tuple[Tuple[Fraction, Fraction], ...]:
        return self._pts

    @property
    def is_lattice(self) -> bool:
        """All coordinates are integers."""
        return self._scale == 1

    @property
    def in_unit_square(self) -> bool:
        return all(0 <= x <= 1 and 0 <= y <= 1 for x, y in self._pts)

    @property
    def width(self) -> Fraction:
        return max(x for x, _ in self._pts) - min(x for x, _ in self._pts)

    @property
    def height(self) -> Fraction:
        return max(y for _, y in self._pts) - min(y for _, y in self._pts)

    # ------------------------------------------------------------------ distances
    @cached_property
    def _dist2(self) -> Tuple[int, ...]:
        ip = self._ip
        return tuple((ax - bx) ** 2 + (ay - by) ** 2 for (ax, ay), (bx, by) in combinations(ip, 2))

    def dist_sq(self, i: int, j: int) -> Fraction:
        """Squared distance between points i and j (in the sorted order of `points`)."""
        (ax, ay), (bx, by) = self._ip[i], self._ip[j]
        return Fraction((ax - bx) ** 2 + (ay - by) ** 2, self._scale ** 2)

    @property
    def min_dist_sq(self) -> Fraction:
        return Fraction(min(self._dist2), self._scale ** 2) if self._dist2 else Fraction(0)

    @property
    def max_dist_sq(self) -> Fraction:
        """Squared diameter."""
        return Fraction(max(self._dist2), self._scale ** 2) if self._dist2 else Fraction(0)

    @cached_property
    def distinct_distances(self) -> int:
        """Number of distinct distances between pairs of points."""
        return len(set(self._dist2))

    @cached_property
    def max_distance_multiplicity(self) -> int:
        """How often the most frequent distance occurs (unit-distance type problems)."""
        counts: Dict[int, int] = {}
        for d in self._dist2:
            counts[d] = counts.get(d, 0) + 1
        return max(counts.values(), default=0)

    def count_dist_sq(self, d2: Any) -> int:
        """Number of pairs at squared distance `d2`."""
        target = Fraction(d2) * self._scale ** 2
        if target.denominator != 1:
            return 0
        return sum(1 for d in self._dist2 if d == target.numerator)

    # ------------------------------------------------------------------ triples
    @cached_property
    def _cross(self) -> Tuple[int, ...]:
        """|cross product| of every triple (twice the triangle area, on the integer grid)."""
        return tuple(
            abs((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) for (ax, ay), (bx, by), (cx, cy) in combinations(self._ip, 3)
        )

    @cached_property
    def collinear_triples(self) -> int:
        return sum(1 for c in self._cross if c == 0)

    @property
    def no_three_collinear(self) -> bool:
        return self.collinear_triples == 0

    @property
    def min_triangle_area(self) -> Fraction:
        """Smallest area of a triangle with vertices in the set (0 if three points are collinear)."""
        return Fraction(min(self._cross), 2 * self._scale ** 2) if self._cross else Fraction(0)

    # ------------------------------------------------------------------ convexity
    @cached_property
    def convex_hull_size(self) -> int:
        """Number of vertices of the convex hull (points on hull edges are not counted)."""
        pts = sorted(set(self._ip))
        if len(pts) <= 2:
            return len(pts)

        def turn(o: Tuple[int, int], a: Tuple[int, int], b: Tuple[int, int]) -> int:
            return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

        lower: List[Tuple[int, int]] = []
        for p in pts:
            while len(lower) >= 2 and turn(lower[-2], lower[-1], p) <= 0:
                lower.pop()
            lower.append(p)
        upper: List[Tuple[int, int]] = []
        for p in reversed(pts):
            while len(upper) >= 2 and turn(upper[-2], upper[-1], p) <= 0:
                upper.pop()
            upper.append(p)
        return len(lower) + len(upper) - 2

    @property
    def in_convex_position(self) -> bool:
        return self.convex_hull_size == self.n


# Rational points on the unit circle from Pythagorean triples (a/c, b/c).
_TRIPLES = ((3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (12, 35, 37), (9, 40, 41))


def _circle_points() -> List[Tuple[str, str]]:
    out = {("1", "0"), ("-1", "0"), ("0", "1"), ("0", "-1")}
    for a, b, c in _TRIPLES:
        for sx in (1, -1):
            for sy in (1, -1):
                out.add((f"{sx * a}/{c}", f"{sy * b}/{c}"))
                out.add((f"{sx * b}/{c}", f"{sy * a}/{c}"))
    return sorted(out)


def house_gate_samples(seed: int = 202612) -> List[Tuple[str, PointSet]]:
    """Small configurations of many kinds (n <= 9); record-breaking constructions need real search."""
    rng = random.Random(seed)
    samples: List[Tuple[str, PointSet]] = []
    circle = _circle_points()
    for n in range(1, 10):
        samples.append(("line", PointSet([[i, 0] for i in range(n)])))
        samples.append(("grid", PointSet([[i % 3, i // 3] for i in range(n)])))
        samples.append(("circle", PointSet([list(p) for p in rng.sample(circle, n)])))
        for _ in range(30):
            q = rng.randint(2, 12)
            pts = {(rng.randint(0, q), rng.randint(0, q)) for _ in range(n)}
            samples.append(("unit_square", PointSet([[f"{a}/{q}", f"{b}/{q}"] for a, b in pts])))
            lat = {(rng.randint(0, 10), rng.randint(0, 10)) for _ in range(n)}
            samples.append(("lattice", PointSet([list(p) for p in lat])))
    return samples


def mutate_points(s: PointSet, rng: random.Random) -> PointSet:
    pts = [list(p) for p in s.points]
    r = rng.random()
    if r < 0.15 and len(pts) < MAX_POINTS:
        q = rng.choice([1, 2, 3, 4, 6, 8, 12])
        pts.append([Fraction(rng.randint(0, q), q), Fraction(rng.randint(0, q), q)])
    elif r < 0.25 and len(pts) > 1:
        pts.pop(rng.randrange(len(pts)))
    else:
        i, k = rng.randrange(len(pts)), rng.randrange(2)
        q = rng.choice([pts[i][k].denominator, 2, 4, 8, 12, 24])
        pts[i][k] = pts[i][k] + Fraction(rng.choice([-2, -1, 1, 2]), q)
    unique = {(x, y) for x, y in pts}
    if len(unique) != len(pts) or any(abs(c.numerator) > MAX_PART or c.denominator > MAX_PART for p in unique for c in p):
        return s
    return PointSet([[_fmt(x), _fmt(y)] for x, y in unique])
