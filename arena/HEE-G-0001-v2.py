"""Every connected triangle-free graph satisfies n <= 2 * alpha(G) + Delta(G) - 1."""

from hee.primitives.graphs import Graph

PROPOSER = "@carol-patch"
OPENED_AT = "2026-11-28T10:00:00Z"


def domain(G: Graph) -> bool:
    return G.is_connected and G.is_triangle_free and G.n >= 3


def check(G: Graph) -> bool:
    return G.n <= 2 * G.independence_number + G.max_degree - 1
