"""Domination number plus matching number never exceeds order n on connected graphs."""

from hee.primitives.graphs import Graph

PROPOSER = "@extremal-lab"
OPENED_AT = "2026-11-28T04:00:00Z"


def domain(G: Graph) -> bool:
    return G.is_connected and G.n >= 3


def check(G: Graph) -> bool:
    return G.domination_number + G.matching_number <= G.n
