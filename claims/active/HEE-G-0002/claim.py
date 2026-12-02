from hee.primitives.graphs import Graph


def domain(G: Graph) -> bool:
    return G.is_connected and G.n >= 3


def check(G: Graph) -> bool:
    return G.graph_energy <= 2 * G.matching_number + G.max_degree + G.independence_number
