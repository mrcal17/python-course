from __future__ import annotations

from typing import Iterator


class Graph:
    """A directed, weighted graph.

    Storage: adjacency list with weights.
    Simple graph semantics: at most one directed edge per (u, v) pair;
    re-adding an edge overwrites the weight. Self-loops are allowed.
    Nodes can be any hashable. BFS/DFS/Dijkstra/topo_sort must iterate
    neighbors in sorted order for deterministic output.
    """

    def __init__(self) -> None:
        raise NotImplementedError

    # ---------- structure ----------

    def add_node(self, n) -> None:
        """Add a node with no edges. No-op if `n` is already present."""
        raise NotImplementedError

    def add_edge(self, u, v, weight=1) -> None:
        """Add or replace the directed edge u -> v with the given weight.

        If `u` or `v` are missing, they're added automatically.
        If the edge already exists, its weight is overwritten.
        """
        raise NotImplementedError

    def remove_node(self, n) -> None:
        """Remove `n` and every incoming or outgoing edge touching it.

        Raises KeyError if `n` isn't in the graph.
        """
        raise NotImplementedError

    def remove_edge(self, u, v) -> None:
        """Remove the directed edge u -> v. Leaves the nodes themselves alone.

        Raises KeyError if the edge isn't present.
        """
        raise NotImplementedError

    # ---------- views ----------

    def neighbors(self, n) -> Iterator[tuple]:
        """Iterator of (neighbor, weight) for outgoing edges, sorted by neighbor.

        Raises KeyError if `n` isn't present.
        """
        raise NotImplementedError

    def nodes(self) -> Iterator:
        """Iterator over nodes in sorted order."""
        raise NotImplementedError

    def edges(self) -> Iterator[tuple]:
        """Iterator over (u, v, weight) triples, sorted by (u, v)."""
        raise NotImplementedError

    # ---------- traversal ----------

    def bfs(self, start) -> Iterator:
        """Yield reachable nodes in BFS order from `start`. Sorted neighbor order.

        Raises KeyError if `start` isn't present.
        """
        raise NotImplementedError

    def dfs(self, start) -> Iterator:
        """Yield reachable nodes in iterative-DFS order from `start`.

        Push neighbors in reverse-sorted order so the smallest-named neighbor
        is popped first (deterministic, matches the natural "left-first" DFS).
        Raises KeyError if `start` isn't present.
        """
        raise NotImplementedError

    # ---------- shortest paths ----------

    def shortest_path(self, src, dst):
        """Dijkstra. Return (path_list, total_weight) or None if unreachable.

        `path_list` includes both endpoints. `shortest_path(x, x) == ([x], 0)`.
        Raises KeyError if either endpoint isn't in the graph.
        Assumes non-negative weights.
        """
        raise NotImplementedError

    # ---------- cycles / ordering ----------

    def has_cycle(self) -> bool:
        """True if the directed graph contains any cycle (self-loops included).

        Use WHITE/GRAY/BLACK coloring.
        """
        raise NotImplementedError

    def topo_sort(self) -> list:
        """Kahn's algorithm with sorted tie-breaking.

        Raises ValueError if the graph has a cycle.
        """
        raise NotImplementedError

    # ---------- connectivity ----------

    def connected_components(self) -> list:
        """Connected components on the *undirected view* of the graph.

        Returns a list of sets, one per component. The list is sorted by the
        sorted-first-element of each set so the output is deterministic.
        """
        raise NotImplementedError
