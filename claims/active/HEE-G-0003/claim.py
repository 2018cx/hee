from hee.primitives.graphs import Graph


def domain(G: Graph) -> bool:
    return G.is_connected and G.n >= 3


def check(G: Graph) -> bool:
    return G.domination_number + G.matching_number <= G.n
