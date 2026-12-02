"""Exact & spectral graph theory primitives and multi-family HouseGate generator."""

from __future__ import annotations

from collections import deque
from functools import cached_property
import random
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from hee.primitives.math_utils import jacobi_eigenvalues_symmetric

MAX_GRAPH_ORDER = 40
FLOAT_SAFETY_EPS = 1e-9


class Graph:
    """Immutable finite simple undirected graph on vertices 0 .. n-1."""

    def __init__(self, n: int, edges: Iterable[Sequence[int]]) -> None:
        if not isinstance(n, int) or isinstance(n, bool):
            raise ValueError("Graph order 'n' must be an integer.")
        if n < 1 or n > MAX_GRAPH_ORDER:
            raise ValueError(f"Graph order 'n' must satisfy 1 <= n <= {MAX_GRAPH_ORDER}, got {n}.")

        adj_mask = [0] * n
        clean_edges: List[Tuple[int, int]] = []
        for e in edges:
            if not isinstance(e, (list, tuple)) or len(e) != 2:
                raise ValueError(f"Each edge must be a [u, v] pair, got {e!r}.")
            u, v = e[0], e[1]
            if not (isinstance(u, int) and isinstance(v, int)) or isinstance(u, bool) or isinstance(v, bool):
                raise ValueError(f"Edge endpoints must be integers, got {e!r}.")
            if u < 0 or u >= n or v < 0 or v >= n:
                raise ValueError(f"Edge ({u}, {v}) out of range for n={n}.")
            if u == v:
                raise ValueError(f"Self-loops are not allowed in simple graphs: ({u}, {v}).")
            if u > v:
                u, v = v, u
            if not (adj_mask[u] & (1 << v)):
                adj_mask[u] |= 1 << v
                adj_mask[v] |= 1 << u
                clean_edges.append((u, v))

        clean_edges.sort()
        self._n = n
        self._edges = tuple(clean_edges)
        self._adj_mask = tuple(adj_mask)
        self._adj_list = tuple(
            tuple(v for v in range(n) if (adj_mask[u] >> v) & 1) for u in range(n)
        )

    @classmethod
    def from_json(cls, data: Dict[str, Any]) -> "Graph":
        if not isinstance(data, dict) or "n" not in data or "edges" not in data:
            raise ValueError("Graph JSON witness must be an object with 'n' and 'edges'.")
        return cls(data["n"], data["edges"])

    def to_json(self) -> Dict[str, Any]:
        return {"n": self._n, "edges": [[u, v] for u, v in self._edges]}

    def witness_complexity(self) -> Tuple[int, int]:
        """Lexicographic complexity key (n, m) used for Minimal Counterexample Shrinking."""
        return (self._n, len(self._edges))

    @property
    def n(self) -> int:
        return self._n

    @property
    def m(self) -> int:
        return len(self._edges)

    @property
    def edges(self) -> Tuple[Tuple[int, int], ...]:
        return self._edges

    @cached_property
    def degrees(self) -> Tuple[int, ...]:
        return tuple(len(nbrs) for nbrs in self._adj_list)

    @property
    def min_degree(self) -> int:
        return min(self.degrees)

    @property
    def max_degree(self) -> int:
        return max(self.degrees)

    @cached_property
    def average_degree(self) -> float:
        return (2.0 * self.m) / self._n

    @cached_property
    def is_regular(self) -> bool:
        return self.min_degree == self.max_degree

    @cached_property
    def is_connected(self) -> bool:
        visited = 1
        queue = deque([0])
        while queue:
            u = queue.popleft()
            for v in self._adj_list[u]:
                if not ((visited >> v) & 1):
                    visited |= 1 << v
                    queue.append(v)
        return visited == (1 << self._n) - 1

    @property
    def is_tree(self) -> bool:
        return self.is_connected and self.m == self._n - 1

    @cached_property
    def is_bipartite(self) -> bool:
        color = [-1] * self._n
        for start in range(self._n):
            if color[start] != -1:
                continue
            color[start] = 0
            q = deque([start])
            while q:
                u = q.popleft()
                for v in self._adj_list[u]:
                    if color[v] == -1:
                        color[v] = 1 - color[u]
                        q.append(v)
                    elif color[v] == color[u]:
                        return False
        return True

    @cached_property
    def triangles(self) -> int:
        total = 0
        masks = self._adj_mask
        for u, v in self._edges:
            common = masks[u] & masks[v]
            total += bin(common).count("1")
        return total // 3

    @property
    def is_triangle_free(self) -> bool:
        return self.triangles == 0

    @cached_property
    def _all_pairs_distances(self) -> Tuple[Tuple[int, ...], ...]:
        inf = 10**9
        dists: List[Tuple[int, ...]] = []
        for s in range(self._n):
            d = [inf] * self._n
            d[s] = 0
            q = deque([s])
            while q:
                u = q.popleft()
                du = d[u] + 1
                for v in self._adj_list[u]:
                    if d[v] == inf:
                        d[v] = du
                        q.append(v)
            dists.append(tuple(d))
        return tuple(dists)

    @cached_property
    def eccentricities(self) -> Tuple[int, ...]:
        if not self.is_connected:
            raise ValueError("eccentricities/diameter/radius require a connected graph.")
        return tuple(max(row) for row in self._all_pairs_distances)

    @property
    def diameter(self) -> int:
        return max(self.eccentricities)

    @property
    def radius(self) -> int:
        return min(self.eccentricities)

    @cached_property
    def wiener_index(self) -> int:
        if not self.is_connected:
            raise ValueError("wiener_index requires a connected graph.")
        total = 0
        mat = self._all_pairs_distances
        for i in range(self._n):
            for j in range(i + 1, self._n):
                total += mat[i][j]
        return total

    @cached_property
    def girth(self) -> int:
        """Shortest cycle length, or 10**9 if acyclic."""
        best = 10**9
        for s in range(self._n):
            dist = [-1] * self._n
            parent = [-1] * self._n
            dist[s] = 0
            q = deque([s])
            while q:
                u = q.popleft()
                if 2 * dist[u] + 1 >= best:
                    break
                for v in self._adj_list[u]:
                    if dist[v] == -1:
                        dist[v] = dist[u] + 1
                        parent[v] = u
                        q.append(v)
                    elif parent[u] != v:
                        cand = dist[u] + dist[v] + 1
                        if cand < best:
                            best = cand
        return best

    @staticmethod
    def _max_clique_from_masks(n: int, masks: Sequence[int]) -> int:
        best = 0

        def color_sort(cands: int) -> Tuple[List[int], List[int]]:
            verts: List[int] = []
            bounds: List[int] = []
            rem = cands
            color = 0
            while rem:
                color += 1
                avail = rem
                while avail:
                    lsb = avail & -avail
                    v = lsb.bit_length() - 1
                    verts.append(v)
                    bounds.append(color)
                    rem ^= lsb
                    avail ^= lsb
                    avail &= ~masks[v]
            return verts, bounds

        def expand(cands: int, size: int) -> None:
            nonlocal best
            if not cands:
                if size > best:
                    best = size
                return
            verts, bounds = color_sort(cands)
            for idx in range(len(verts) - 1, -1, -1):
                if size + bounds[idx] <= best:
                    return
                v = verts[idx]
                expand(cands & masks[v], size + 1)
                cands ^= 1 << v

        expand((1 << n) - 1, 0)
        return best

    @cached_property
    def clique_number(self) -> int:
        return self._max_clique_from_masks(self._n, self._adj_mask)

    @cached_property
    def independence_number(self) -> int:
        all_bits = (1 << self._n) - 1
        comp_masks = [all_bits ^ self._adj_mask[u] ^ (1 << u) for u in range(self._n)]
        return self._max_clique_from_masks(self._n, comp_masks)

    @cached_property
    def chromatic_number(self) -> int:
        if self.m == 0:
            return 1
        if self.is_bipartite:
            return 2

        n = self._n
        adj = self._adj_mask
        lower = max(3, self.clique_number)

        # Greedy DSATUR upper bound
        colors = [-1] * n
        sat_masks = [0] * n
        uncolored = set(range(n))
        while uncolored:
            u = max(uncolored, key=lambda x: (bin(sat_masks[x]).count("1"), self.degrees[x]))
            used = sat_masks[u]
            c = 0
            while (used >> c) & 1:
                c += 1
            colors[u] = c
            uncolored.remove(u)
            for v in self._adj_list[u]:
                if v in uncolored:
                    sat_masks[v] |= 1 << c
        best = max(colors) + 1
        if best == lower:
            return best

        color_class_masks = [0] * best
        assigned = [-1] * n
        sat = [0] * n

        def dfs(colored_count: int, num_used: int) -> None:
            nonlocal best
            if num_used >= best:
                return
            if colored_count == n:
                best = num_used
                return
            # Choose uncolored vertex with maximum saturation
            u = -1
            best_key = (-1, -1)
            for v in range(n):
                if assigned[v] == -1:
                    key = (bin(sat[v]).count("1"), self.degrees[v])
                    if key > best_key:
                        best_key = key
                        u = v

            limit = min(num_used + 1, best - 1)
            for c in range(limit):
                if color_class_masks[c] & adj[u]:
                    continue
                assigned[u] = c
                color_class_masks[c] ^= 1 << u
                old_sats: List[Tuple[int, int]] = []
                bit_c = 1 << c
                for nb in self._adj_list[u]:
                    if assigned[nb] == -1 and not (sat[nb] & bit_c):
                        old_sats.append((nb, sat[nb]))
                        sat[nb] |= bit_c

                dfs(colored_count + 1, max(num_used, c + 1))

                for nb, prev in old_sats:
                    sat[nb] = prev
                color_class_masks[c] ^= 1 << u
                assigned[u] = -1
                if best == lower:
                    return

        dfs(0, 0)
        return best

    @cached_property
    def domination_number(self) -> int:
        n = self._n
        closed = [self._adj_mask[u] | (1 << u) for u in range(n)]
        full = (1 << n) - 1
        max_cov = max(bin(c).count("1") for c in closed)

        # Greedy initial upper bound
        covered = 0
        best = 0
        while covered != full:
            u = max(range(n), key=lambda x: bin(closed[x] & ~covered).count("1"))
            covered |= closed[u]
            best += 1

        def search(cov: int, depth: int) -> None:
            nonlocal best
            if cov == full:
                if depth < best:
                    best = depth
                return
            rem_cnt = bin(full ^ cov).count("1")
            if depth + (rem_cnt + max_cov - 1) // max_cov >= best:
                return
            # Pick uncovered vertex with fewest dominators
            un = full ^ cov
            target = -1
            min_doms = n + 1
            tmp = un
            while tmp:
                lsb = tmp & -tmp
                v = lsb.bit_length() - 1
                cnt = bin(closed[v]).count("1")
                if cnt < min_doms:
                    min_doms = cnt
                    target = v
                tmp ^= lsb

            doms: List[int] = []
            cand_mask = closed[target]
            while cand_mask:
                lsb = cand_mask & -cand_mask
                u = lsb.bit_length() - 1
                doms.append(u)
                cand_mask ^= lsb
            doms.sort(key=lambda x: bin(closed[x] & ~cov).count("1"), reverse=True)
            for u in doms:
                new_cov = cov | closed[u]
                if new_cov != cov:
                    search(new_cov, depth + 1)

        search(0, 0)
        return best

    @cached_property
    def matching_number(self) -> int:
        """Exact maximum matching size via Edmonds' Blossom algorithm."""
        n = self._n
        adj = self._adj_list
        match = [-1] * n
        p = [-1] * n
        base = list(range(n))
        used = [False] * n
        blossom = [False] * n

        def lca(a: int, b: int) -> int:
            visited = [False] * n
            while True:
                a = base[a]
                visited[a] = True
                if match[a] == -1:
                    break
                a = p[match[a]]
            while True:
                b = base[b]
                if visited[b]:
                    return b
                b = p[match[b]]

        def mark_path(v: int, b: int, children: int) -> None:
            while base[v] != b:
                blossom[base[v]] = blossom[base[match[v]]] = True
                p[v] = children
                children = match[v]
                v = p[match[v]]

        def find_path(root: int) -> int:
            for i in range(n):
                used[i] = False
                p[i] = -1
                base[i] = i
            used[root] = True
            q = deque([root])
            while q:
                v = q.popleft()
                for to in adj[v]:
                    if base[v] == base[to] or match[v] == to:
                        continue
                    if to == root or (match[to] != -1 and p[match[to]] != -1):
                        curbase = lca(v, to)
                        for i in range(n):
                            blossom[i] = False
                        mark_path(v, curbase, to)
                        mark_path(to, curbase, v)
                        for i in range(n):
                            if blossom[base[i]]:
                                base[i] = curbase
                                if not used[i]:
                                    used[i] = True
                                    q.append(i)
                    elif p[to] == -1:
                        p[to] = v
                        if match[to] == -1:
                            return to
                        to_m = match[to]
                        used[to_m] = True
                        q.append(to_m)
            return -1

        for i in range(n):
            if match[i] == -1:
                v = find_path(i)
                while v != -1:
                    pv = p[v]
                    ppv = match[pv]
                    match[v] = pv
                    match[pv] = v
                    v = ppv

        return sum(1 for x in match if x != -1) // 2

    @cached_property
    def adjacency_eigenvalues(self) -> Tuple[float, ...]:
        mat = [
            [1.0 if ((self._adj_mask[i] >> j) & 1) else 0.0 for j in range(self._n)]
            for i in range(self._n)
        ]
        return tuple(jacobi_eigenvalues_symmetric(mat))

    @property
    def spectral_radius(self) -> float:
        return self.adjacency_eigenvalues[0]

    @property
    def min_eigenvalue(self) -> float:
        return self.adjacency_eigenvalues[-1]

    @cached_property
    def graph_energy(self) -> float:
        return sum(abs(ev) for ev in self.adjacency_eigenvalues)

    @cached_property
    def laplacian_eigenvalues(self) -> Tuple[float, ...]:
        mat = [
            [
                float(self.degrees[i])
                if i == j
                else (-1.0 if ((self._adj_mask[i] >> j) & 1) else 0.0)
                for j in range(self._n)
            ]
            for i in range(self._n)
        ]
        return tuple(jacobi_eigenvalues_symmetric(mat))

    @property
    def laplacian_spectral_radius(self) -> float:
        return self.laplacian_eigenvalues[0]

    @property
    def algebraic_connectivity(self) -> float:
        if self._n < 2:
            return 0.0
        return max(0.0, self.laplacian_eigenvalues[-2])


# Convenience functional aliases for readable 10-line claims
def spectral_radius(G: Graph) -> float:
    return G.spectral_radius


def algebraic_connectivity(G: Graph) -> float:
    return G.algebraic_connectivity


def graph_energy(G: Graph) -> float:
    return G.graph_energy


# ---------------------------------------------------------------------------
# Classic Constructors & Multi-Family HouseGate Generator
# ---------------------------------------------------------------------------

def path_graph(n: int) -> Graph:
    return Graph(n, [(i, i + 1) for i in range(n - 1)])


def cycle_graph(n: int) -> Graph:
    return Graph(n, [(i, (i + 1) % n) for i in range(n)])


def star_graph(n: int) -> Graph:
    return Graph(n, [(0, i) for i in range(1, n)])


def complete_graph(n: int) -> Graph:
    return Graph(n, [(i, j) for i in range(n) for j in range(i + 1, n)])


def complete_bipartite_graph(a: int, b: int) -> Graph:
    return Graph(a + b, [(i, a + j) for i in range(a) for j in range(b)])


def wheel_graph(n: int) -> Graph:
    edges = [(0, i) for i in range(1, n)] + [(i, 1 + (i % (n - 1))) for i in range(1, n)]
    return Graph(n, edges)


def petersen_graph() -> Graph:
    outer = [(i, (i + 1) % 5) for i in range(5)]
    spokes = [(i, i + 5) for i in range(5)]
    inner = [(5 + i, 5 + ((i + 2) % 5)) for i in range(5)]
    return Graph(10, outer + spokes + inner)


def house_gate_samples(seed: int = 202612) -> List[Tuple[str, Graph]]:
    """Deterministic 6-family HouseGate suite up to n=8 to block trivial false claims."""
    rng = random.Random(seed)
    samples: List[Tuple[str, Graph]] = []

    # Family 1: Exhaustive connected graphs on n=3, 4, 5
    for n in (3, 4, 5):
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
        for mask in range(1 << len(pairs)):
            edges = [pairs[k] for k in range(len(pairs)) if (mask >> k) & 1]
            g = Graph(n, edges)
            if g.is_connected:
                samples.append(("exhaustive_small", g))

    # Family 2: Trees, Stars, Paths, Caterpillars (n=4..8)
    for n in range(4, 9):
        samples.append(("trees", path_graph(n)))
        samples.append(("trees", star_graph(n)))
        for _ in range(12):
            edges = [(i, rng.randrange(0, i)) for i in range(1, n)]
            samples.append(("trees", Graph(n, edges)))

    # Family 3: Extremal structured families (Cycles, Wheels, Complete, Complete Bipartite)
    for n in range(4, 9):
        samples.append(("extremal", cycle_graph(n)))
        samples.append(("extremal", wheel_graph(n)))
        samples.append(("extremal", complete_graph(n)))
        for a in range(1, n // 2 + 1):
            samples.append(("extremal", complete_bipartite_graph(a, n - a)))

    # Family 4: Sparse random graphs (n=6..8, p=0.3)
    for _ in range(80):
        n = rng.randint(6, 8)
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
        edges = [e for e in pairs if rng.random() < 0.30]
        g = Graph(n, edges)
        if g.is_connected:
            samples.append(("sparse_random", g))

    # Family 5: Dense random graphs (n=6..8, p=0.72)
    for _ in range(80):
        n = rng.randint(6, 8)
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
        edges = [e for e in pairs if rng.random() < 0.72]
        g = Graph(n, edges)
        if g.is_connected:
            samples.append(("dense_random", g))

    # Family 6: Circulant & disconnected graphs (for claims that allow disconnected)
    for n in range(6, 9):
        for step in (2, 3):
            edges = [(i, (i + 1) % n) for i in range(n)] + [(i, (i + step) % n) for i in range(n)]
            samples.append(("circulant", Graph(n, edges)))

    return samples


def mutate_graph(g: Graph, rng: random.Random) -> Graph:
    """Single-step edge toggle / rewire mutation used by `hee hunt` local search."""
    n = g.n
    edge_set = set(g.edges)
    if rng.random() < 0.15 and 4 <= n < 18:
        # Grow or shrink vertex count occasionally
        if rng.random() < 0.65:
            new_n = n + 1
            new_edges = list(edge_set)
            k = rng.randint(1, min(3, n))
            for v in rng.sample(range(n), k):
                new_edges.append((v, n))
            return Graph(new_n, new_edges)
        else:
            drop = rng.randrange(n)
            remap = [i for i in range(n) if i != drop]
            idx = {old: new for new, old in enumerate(remap)}
            new_edges = [(idx[u], idx[v]) for u, v in edge_set if u != drop and v != drop]
            if new_edges:
                return Graph(n - 1, new_edges)

    u, v = rng.sample(range(n), 2)
    if u > v:
        u, v = v, u
    if (u, v) in edge_set:
        if len(edge_set) > 1:
            edge_set.remove((u, v))
    else:
        edge_set.add((u, v))
    return Graph(n, edge_set)
