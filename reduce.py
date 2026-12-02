"""
Implement Dhar's burning algorithm for finding reduced representative 
of an (effective) divisor on a graph
"""

from __future__ import annotations

from collections import Counter
from typing import Hashable, TypeVar
import networkx as nx

V = TypeVar("V", bound=Hashable)

def canonical_div(G: nx.Graph[V]) -> Counter[V]:
    """
    returns canonical divisor of G, as a Counter object
    G = networkx graph
    """
    K = Counter()
    for v in G.nodes():
        K[v] = G.degree[v] - 2
    return K

def reduce_canonical(G: nx.Graph[V], q: V, K_rep: Counter[V] | None = None) -> Counter[V]:
    """
    returns reduced representative of K(G) at q
    Args:
        G: networkx graph
        q: vertex of G
    """
    if K_rep is None:
        red_K = canonical_div(G)
    else:
        red_K = K_rep
    # check that q is a vertex of G
    if not (q in G.nodes()):
        raise ValueError("node " + str(q) + " not in graph")
    # set initial PL function values, for function with divisor K - red_K.
    # "voltage" is a node attribute: voltage(v) = number of rounds v spent
    # on fire (burned), so q (always burned) ends with the max voltage.
    # Net chip flow from u to w is then voltage(w) - voltage(u): chips move
    # from the less-burned (lower-voltage) side towards the more-burned
    # (higher-voltage) side.
    nx.set_node_attributes(G, 0, "voltage")
    # repeat process: set fire at q, fire chips towards fire
    while True:
        (burned, noFire, frontier) = set_fire(G, red_K, q)
        # check whether whole graph is on fire
        if not burned:
            # print("before div:", red_K)
            chip_firing(G, red_K, noFire, frontier)
            # print("after div:", red_K)
        else:
            return red_K

def chip_firing(G: nx.Graph[V], red_K: Counter[V], noFire: nx.Graph[V], frontier: list[V]) -> None:
    """
    Arguments:
        G: networkx graph
        red_K: current candidate for reduced divisor of (K,q)
        noFire: subgraph of G where ...
        frontier: list of vertices of G
    """
    # WARNING: modifies red_K and G's "voltage" node attribute in place
    # print("  fire chips on ", NoFire.nodes())
    # print("  with frontier", frontier)
    for v in frontier:
        for w in G.adj[v]:
            if not (w in noFire.nodes()):
                red_K[w] += 1
                red_K[v] -= 1
    # every burned vertex (not in the unburned/firing set this round) gains
    # one unit of voltage
    burned = G.nodes() - noFire.nodes()
    for v in burned:
        G.nodes[v]["voltage"] += 1

def set_fire(G: nx.Graph[V], D: Counter[V], q: V) -> tuple[bool, nx.Graph[V], list[V]]:
    """
    Implements main loop of Dhar's burning algorithm.
    args:
        G: networkx graph
        D: divisor on V(G)
        q: vertex of G where we start a fire
    returns (bool, NoFire, frontier) where
        bool: whether fire has spread to whole graph
        NoFire: subgraph of G which is not on fire
        frontier: boundary of NoFire, as list of vertices
    """
    # initialize "fire" and "no fire" subgraphs
    fire = nx.Graph()
    no_fire = G.copy()
    
    # set q on fire, spread to q-edges
    fire.add_node(q)
    fire.add_edges_from(G.edges(q))
    no_fire.remove_node(q)
    
    # initialize "frontier" = boundary between fire and no-fire (i.e. intersection of
    # vertex sets)
    frontier = list(G.adj[q])

    # spread fire to undefended vertices
    while True:
        # print("frontier: ", frontier)
        # fire_defended = False if fire spreads past firefighters
        fire_defended = True
        next_frontier = frontier.copy()
        for v in frontier:
            # fire.degree[v] = number of incoming fires
            # D[v] = number of defending firefighters
            if fire.degree[v] > D[v]:
                # fire spreads past v, set neighbors on fire
                fire_defended = False
                next_frontier.remove(v)
                # print("testing vertex ", v)
                # print("add nodes to frontier: ", list(NoFire.adj[v]))
                for w in no_fire.adj[v]:
                    if not (w in next_frontier): next_frontier.append(w)
                # next_frontier = [*next_frontier, *(NoFire.adj[v])]
                no_fire.remove_node(v)
                fire.add_edges_from(G.edges(v))
        if fire_defended:
            # print("fire defended")
            # return data to apply chip firing move towards fire
            return (False, no_fire, frontier)
        # print("next frontier: ", next_frontier)
        if not next_frontier: 
            # frontier is empty, so fire has spread to the whole graph
            # print("empty frontier")
            return (True, no_fire, [])
        frontier = next_frontier

def q_effective_rep(G: nx.Graph[V], D: Counter[V], q: V) -> Counter[V]:
    """
    returns representative in [D] effective away from q
    Args:
        G: networkx graph, 
        D: divisor on V(G), 
        q: vertex of G
    """
    pass
