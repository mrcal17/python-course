# Module 19 Capstone: `Graph`

## Goal

Build a directed weighted graph class — `Graph` — with the core algorithms from the module wired up: BFS, DFS, Dijkstra's shortest path, cycle detection, topological sort, and connected components on the undirected view. By the end you'll have a small from-scratch graph library: adjacency-list storage, ten methods, everything O(V + E) or O((V + E) log V) where it should be.

## Why it matters

Graph libraries like NetworkX wrap the same internal machinery in a friendlier API. Writing your own — even one-tenth the size — forces you to confront the design decisions that the library hides: how do you store edges, do you allow parallel edges, what does a visited set look like when nodes are arbitrary hashables, how do you keep Dijkstra deterministic when several paths tie? The algorithms are simple; the glue is where clarity pays off.

This capstone also works as a reference you keep coming back to. Graph problems in interviews, in production code, in leetcode — they all decompose into the same three or four skeletons. Having built them once, from first principles, means you recognize them instantly when they appear.

## Graph semantics

- **Directed and weighted.** Every edge has a direction (u -> v, not the reverse) and a numeric weight (default 1).
- **Simple graph.** At most one edge from any given u to v. `add_edge(u, v, weight=3)` followed by `add_edge(u, v, weight=5)` *replaces* the weight; it does not add a parallel edge.
- **Self-loops allowed.** `add_edge("A", "A")` is valid.
- **Nodes are arbitrary hashables.** Strings, ints, tuples — anything you can put in a dict key.
- **Deterministic iteration.** BFS, DFS, Dijkstra, and topo_sort must iterate neighbors in `sorted` order so tests can pin exact outputs.

## Required API

Implement the following methods:

- **`Graph()`** — construct an empty graph.

- **`add_node(n)`** — add a node with no edges. Idempotent: adding an existing node is a no-op.

- **`add_edge(u, v, weight=1)`** — add (or replace) a directed edge from `u` to `v`. If `u` or `v` is not yet in the graph, add it automatically. If the edge already exists, the new weight overwrites the old.

- **`remove_node(n)`** — remove node `n` and every edge touching it (both incoming and outgoing). Raise `KeyError` if the node isn't present.

- **`remove_edge(u, v)`** — remove the directed edge `u -> v`. Raise `KeyError` if the edge isn't present. Leaves the nodes themselves in the graph.

- **`neighbors(n) -> Iterator[tuple[node, weight]]`** — iterator yielding `(neighbor, weight)` pairs for outgoing edges of `n`, in sorted-by-neighbor order. Raise `KeyError` if `n` isn't present.

- **`nodes() -> Iterator[node]`** — iterator over nodes in sorted order.

- **`edges() -> Iterator[tuple[node, node, weight]]`** — iterator over `(u, v, weight)` triples in sorted order (sorted by `u`, then by `v`).

- **`bfs(start) -> Iterator[node]`** — BFS order from `start`, yielding each reachable node exactly once. Iterate neighbors in sorted order for determinism. Raise `KeyError` if `start` isn't present.

- **`dfs(start) -> Iterator[node]`** — iterative DFS order from `start`. To match the natural "go left first" order, push neighbors onto the stack in *reverse* sorted order so that sorted-smallest is popped first. Raise `KeyError` if `start` isn't present.

- **`shortest_path(src, dst) -> tuple[list[node], number] | None`** — Dijkstra's algorithm. Return `(path, total_weight)` where `path` is a list of nodes from `src` to `dst` inclusive, or `None` if `dst` is unreachable from `src`. Tie-breaking is deterministic via sorted neighbor iteration. Raise `KeyError` if `src` or `dst` is not in the graph. `shortest_path(x, x) == ([x], 0)`.

- **`has_cycle() -> bool`** — `True` if the directed graph contains any cycle (including self-loops). Use WHITE/GRAY/BLACK coloring.

- **`topo_sort() -> list[node]`** — a valid topological order. Raise `ValueError` if the graph has a cycle. Use Kahn's algorithm with sorted tie-breaking (so the result is deterministic and lexicographically smallest).

- **`connected_components() -> list[set[node]]`** — on the **undirected view** of the graph (treat every edge as bidirectional), return a list of sets, one per connected component. The list itself is sorted by the sorted-first-element of each set for deterministic ordering.

## Rules

- Python 3.12+.
- Standard library only — `collections.deque`, `heapq`, `math`, `itertools` are all fair game. No NumPy, no NetworkX.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — internal representation</summary>

Store edges as a nested dict: `self._adj: dict[node, dict[node, number]]`. `self._adj[u][v] = weight` captures the directed edge and its weight. `add_node(n)` becomes `self._adj.setdefault(n, {})`. `add_edge(u, v, w)` calls `add_node` on both, then sets `self._adj[u][v] = w`. Replacing an existing edge's weight is just an overwrite — no parallel-edge machinery needed.

`remove_node(n)` pops `self._adj[n]` (the outgoing edges) and then iterates `self._adj.values()` popping any dict that has `n` as a key (the incoming edges).

</details>

<details>
<summary>Hint 2 — deterministic DFS via reverse-sorted push</summary>

Iterative DFS with a stack naturally visits children in reverse-of-push order. To make the traversal visit the smallest-named neighbor first, push neighbors in `reversed(sorted(...))` order. That way when you `pop()`, you get the smallest name first.

```python
stack = [start]
visited = {start}
while stack:
    node = stack.pop()
    yield node
    for nb in reversed(sorted(self._adj[node])):
        if nb not in visited:
            visited.add(nb)
            stack.append(nb)
```

</details>

<details>
<summary>Hint 3 — Dijkstra with sorted tie-breaking</summary>

Heap entries as `(distance, node)` tuples sort lexicographically — distance first, node second. If two paths tie on total weight, the node name breaks the tie. Combined with iterating neighbors in sorted order when relaxing edges, this pins the output deterministically.

Skip stale heap entries with `if d > dist[node]: continue`. Early-exit when the popped node is `dst`. Reconstruct the path by walking a `parent` dict backwards from `dst` to `src` and reversing.

</details>

<details>
<summary>Hint 4 — has_cycle using coloring</summary>

```python
WHITE, GRAY, BLACK = 0, 1, 2
color = {n: WHITE for n in self._adj}

def dfs(node):
    color[node] = GRAY
    for nb in self._adj[node]:
        if color[nb] == GRAY:
            return True                        # back edge: cycle
        if color[nb] == WHITE and dfs(nb):
            return True
    color[node] = BLACK
    return False

return any(color[n] == WHITE and dfs(n) for n in self._adj)
```

A plain visited set would false-positive on any DAG shaped like a diamond — the GRAY/BLACK distinction is what makes this correct.

</details>

<details>
<summary>Hint 5 — topo_sort via Kahn with sorted ties</summary>

Standard Kahn's, but:

- Build in-degrees by iterating every edge `(u, v)` and doing `in_deg[v] += 1`. (Don't increment `u` — that's the classic direction-confusion bug.)
- Use a **min-heap** (`heapq`) instead of a plain deque so the smallest-named zero-in-degree node is always picked next. That gives lexicographically smallest topological order and makes the test output deterministic.
- When iterating outgoing edges of the popped node, iterate in sorted order too.
- If the output list doesn't cover all nodes at the end, raise `ValueError("graph has a cycle")`.

</details>

<details>
<summary>Hint 6 — connected_components on the undirected view</summary>

Build an undirected adjacency view first: for every directed edge `u -> v`, put `v` in `undirected[u]` and `u` in `undirected[v]`. Then run BFS (or DFS) from each unvisited node and collect everything reachable into a set. That set is one component.

```python
undirected = {n: set() for n in self._adj}
for u in self._adj:
    for v in self._adj[u]:
        undirected[u].add(v)
        undirected[v].add(u)

components = []
visited = set()
for start in sorted(self._adj):
    if start in visited:
        continue
    # BFS from start, collecting into a set
    ...

# Sort the list of components by the sorted-first-element of each
components.sort(key=lambda s: sorted(s)[0])
return components
```

</details>

## Reference

See the lecture sections for concept refreshers: `../../src/content/modules/19-graphs/`
