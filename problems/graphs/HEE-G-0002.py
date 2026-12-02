"""Graph energy never exceeds 2 * matching_number(G) + Delta(G) + alpha(G)."""

from hee.primitives.graphs import Graph

PROPOSER = "@spectral-scout"
OPENED_AT = "2026-11-29T12:00:00Z"


def domain(G: Graph) -> bool:
    return G.is_connected and G.n >= 3


def check(G: Graph) -> bool:
    return G.graph_energy <= 2 * G.matching_number + G.max_degree + G.independence_number
