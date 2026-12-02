from hee.primitives.graphs import Graph


def domain(G: Graph) -> bool:
    return G.is_connected and G.is_triangle_free and G.n >= 3


def check(G: Graph) -> bool:
    return G.n <= 2 * G.independence_number + G.max_degree - 1
