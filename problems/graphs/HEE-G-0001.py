"""Every connected triangle-free graph satisfies n <= alpha(G) + Delta(G) + 2."""

from hee.primitives.graphs import Graph

PROPOSER = "@bob-graph"
OPENED_AT = "2026-11-26T08:00:00Z"


def domain(G: Graph) -> bool:
    return G.is_connected and G.is_triangle_free and G.n >= 3


def check(G: Graph) -> bool:
    return G.n <= G.independence_number + G.max_degree + 2
