from __future__ import annotations

import pytest

from starter import Graph


# ---------- empty graph ----------

def test_empty_graph_has_no_nodes_or_edges():
    g = Graph()
    assert list(g.nodes()) == []
    assert list(g.edges()) == []


def test_empty_graph_has_no_cycle():
    g = Graph()
    assert g.has_cycle() is False


def test_empty_graph_topo_sort_is_empty_list():
    g = Graph()
    assert g.topo_sort() == []


def test_empty_graph_connected_components_is_empty_list():
    g = Graph()
    assert g.connected_components() == []


# ---------- single node / basic structure ----------

def test_single_node_graph():
    g = Graph()
    g.add_node("A")
    assert list(g.nodes()) == ["A"]
    assert list(g.edges()) == []
    assert list(g.neighbors("A")) == []
    assert g.has_cycle() is False
    assert g.topo_sort() == ["A"]
    assert g.connected_components() == [{"A"}]


def test_add_node_is_idempotent():
    g = Graph()
    g.add_node("A")
    g.add_node("A")
    assert list(g.nodes()) == ["A"]


def test_add_edge_auto_adds_nodes():
    g = Graph()
    g.add_edge("A", "B")
    assert set(g.nodes()) == {"A", "B"}


def test_add_edge_default_weight_is_one():
    g = Graph()
    g.add_edge("A", "B")
    assert list(g.edges()) == [("A", "B", 1)]


def test_add_edge_overwrites_weight():
    g = Graph()
    g.add_edge("A", "B", weight=3)
    g.add_edge("A", "B", weight=7)
    # Should be one edge with weight 7, not two parallel edges.
    assert list(g.edges()) == [("A", "B", 7)]


def test_nodes_and_edges_sorted():
    g = Graph()
    # Insert in a scrambled order to confirm output is sorted.
    for n in ["C", "A", "B"]:
        g.add_node(n)
    g.add_edge("C", "A", weight=1)
    g.add_edge("A", "B", weight=2)
    g.add_edge("B", "C", weight=3)
    assert list(g.nodes()) == ["A", "B", "C"]
    assert list(g.edges()) == [("A", "B", 2), ("B", "C", 3), ("C", "A", 1)]


def test_neighbors_sorted_with_weights():
    g = Graph()
    g.add_edge("A", "C", weight=5)
    g.add_edge("A", "B", weight=1)
    g.add_edge("A", "D", weight=3)
    assert list(g.neighbors("A")) == [("B", 1), ("C", 5), ("D", 3)]


# ---------- removal ----------

def test_remove_edge_removes_only_that_edge():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("A", "C")
    g.remove_edge("A", "B")
    assert list(g.edges()) == [("A", "C", 1)]
    # Nodes still present.
    assert set(g.nodes()) == {"A", "B", "C"}


def test_remove_edge_missing_raises_key_error():
    g = Graph()
    g.add_node("A")
    g.add_node("B")
    with pytest.raises(KeyError):
        g.remove_edge("A", "B")


def test_remove_node_removes_all_touching_edges():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "C")
    g.add_edge("C", "B")
    g.add_edge("B", "B")  # self-loop also gone
    g.remove_node("B")
    assert set(g.nodes()) == {"A", "C"}
    assert list(g.edges()) == []


def test_remove_node_missing_raises_key_error():
    g = Graph()
    with pytest.raises(KeyError):
        g.remove_node("ghost")


def test_neighbors_missing_raises_key_error():
    g = Graph()
    with pytest.raises(KeyError):
        list(g.neighbors("ghost"))


# ---------- BFS ----------

def test_bfs_single_node():
    g = Graph()
    g.add_node("A")
    assert list(g.bfs("A")) == ["A"]


def test_bfs_line():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "C")
    g.add_edge("C", "D")
    assert list(g.bfs("A")) == ["A", "B", "C", "D"]


def test_bfs_sorted_neighbor_expansion():
    # A has three children — BFS must visit them in sorted order.
    g = Graph()
    g.add_edge("A", "C")
    g.add_edge("A", "B")
    g.add_edge("A", "D")
    assert list(g.bfs("A")) == ["A", "B", "C", "D"]


def test_bfs_on_cycle_terminates_and_no_duplicates():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "C")
    g.add_edge("C", "A")
    result = list(g.bfs("A"))
    assert result == ["A", "B", "C"]   # sorted-neighbor BFS from A
    assert len(result) == len(set(result))


def test_bfs_missing_start_raises():
    g = Graph()
    with pytest.raises(KeyError):
        list(g.bfs("ghost"))


# ---------- DFS ----------

def test_dfs_line():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "C")
    g.add_edge("C", "D")
    assert list(g.dfs("A")) == ["A", "B", "C", "D"]


def test_dfs_sorted_left_first_on_branch():
    # At A: neighbors {B, C}. DFS should go A, B, (B's subtree), C.
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("A", "C")
    g.add_edge("B", "D")
    g.add_edge("C", "E")
    assert list(g.dfs("A")) == ["A", "B", "D", "C", "E"]


def test_dfs_on_cycle_terminates_and_no_duplicates():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "A")
    result = list(g.dfs("A"))
    assert sorted(result) == ["A", "B"]
    assert len(result) == len(set(result))


def test_dfs_missing_start_raises():
    g = Graph()
    with pytest.raises(KeyError):
        list(g.dfs("ghost"))


# ---------- Dijkstra / shortest_path ----------

def test_shortest_path_same_node():
    g = Graph()
    g.add_node("A")
    assert g.shortest_path("A", "A") == (["A"], 0)


def test_shortest_path_single_edge():
    g = Graph()
    g.add_edge("A", "B", weight=5)
    assert g.shortest_path("A", "B") == (["A", "B"], 5)


def test_shortest_path_prefers_cheaper_longer_hop():
    # Direct A->C = 10, but A->B->C = 1+1 = 2.
    g = Graph()
    g.add_edge("A", "B", weight=1)
    g.add_edge("B", "C", weight=1)
    g.add_edge("A", "C", weight=10)
    assert g.shortest_path("A", "C") == (["A", "B", "C"], 2)


def test_shortest_path_none_when_unreachable():
    g = Graph()
    g.add_edge("A", "B")
    g.add_node("X")
    assert g.shortest_path("A", "X") is None


def test_shortest_path_deterministic_tie_break_via_sorted():
    # Two paths both cost 2: A->B->D and A->C->D. With sorted-neighbor
    # tie-breaking, the lexicographically smaller intermediate wins (B < C).
    g = Graph()
    g.add_edge("A", "B", weight=1)
    g.add_edge("A", "C", weight=1)
    g.add_edge("B", "D", weight=1)
    g.add_edge("C", "D", weight=1)
    path, total = g.shortest_path("A", "D")
    assert total == 2
    assert path == ["A", "B", "D"]


def test_shortest_path_larger_graph():
    g = Graph()
    g.add_edge("A", "B", weight=4)
    g.add_edge("A", "C", weight=2)
    g.add_edge("C", "B", weight=1)
    g.add_edge("B", "D", weight=3)
    g.add_edge("C", "D", weight=5)
    # A->C = 2, A->C->B = 3, A->C->B->D = 6, A->C->D = 7. So 6 wins.
    path, total = g.shortest_path("A", "D")
    assert total == 6
    assert path == ["A", "C", "B", "D"]


def test_shortest_path_missing_endpoint_raises():
    g = Graph()
    g.add_node("A")
    with pytest.raises(KeyError):
        g.shortest_path("A", "ghost")
    with pytest.raises(KeyError):
        g.shortest_path("ghost", "A")


# ---------- cycles ----------

def test_has_cycle_line_is_false():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "C")
    assert g.has_cycle() is False


def test_has_cycle_simple_cycle_is_true():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "C")
    g.add_edge("C", "A")
    assert g.has_cycle() is True


def test_has_cycle_self_loop_is_true():
    g = Graph()
    g.add_edge("A", "A")
    assert g.has_cycle() is True


def test_has_cycle_diamond_dag_is_false():
    # A -> B, A -> C, B -> D, C -> D — the classic case where a plain
    # visited-set cycle checker gives a false positive.
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("A", "C")
    g.add_edge("B", "D")
    g.add_edge("C", "D")
    assert g.has_cycle() is False


def test_has_cycle_detects_cycle_not_reachable_from_first_node():
    # A is a free-standing node; the cycle is in a disconnected component.
    g = Graph()
    g.add_node("A")
    g.add_edge("X", "Y")
    g.add_edge("Y", "X")
    assert g.has_cycle() is True


# ---------- topological sort ----------

def test_topo_sort_line():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "C")
    assert g.topo_sort() == ["A", "B", "C"]


def test_topo_sort_diamond_dag_deterministic():
    # A -> B, A -> C, B -> D, C -> D.
    # Sorted tie-breaking pulls B before C at the free-node step.
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("A", "C")
    g.add_edge("B", "D")
    g.add_edge("C", "D")
    assert g.topo_sort() == ["A", "B", "C", "D"]


def test_topo_sort_raises_on_cycle():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "A")
    with pytest.raises(ValueError):
        g.topo_sort()


def test_topo_sort_respects_dependencies():
    # Clothing example: every item must come after its requirements.
    g = Graph()
    g.add_edge("socks", "shoes")
    g.add_edge("pants", "shoes")
    g.add_edge("pants", "belt")
    g.add_edge("underwear", "pants")
    g.add_node("shirt")
    order = g.topo_sort()
    assert set(order) == {"socks", "shoes", "pants", "belt", "underwear", "shirt"}
    # Check dependency: each predecessor appears before each successor.
    pos = {n: i for i, n in enumerate(order)}
    assert pos["socks"] < pos["shoes"]
    assert pos["pants"] < pos["shoes"]
    assert pos["pants"] < pos["belt"]
    assert pos["underwear"] < pos["pants"]


# ---------- connected components (undirected view) ----------

def test_connected_components_single_component():
    g = Graph()
    g.add_edge("A", "B")
    g.add_edge("B", "C")
    assert g.connected_components() == [{"A", "B", "C"}]


def test_connected_components_disconnected_graph():
    g = Graph()
    # Component 1: A - B
    g.add_edge("A", "B")
    # Component 2: C - D - E
    g.add_edge("C", "D")
    g.add_edge("D", "E")
    # Component 3: isolated node F
    g.add_node("F")
    components = g.connected_components()
    assert components == [{"A", "B"}, {"C", "D", "E"}, {"F"}]


def test_connected_components_directed_edge_still_connects_undirected_view():
    # Directed A -> B, but on the undirected view they're in the same component.
    g = Graph()
    g.add_edge("A", "B")
    assert g.connected_components() == [{"A", "B"}]
