# Module 18 Capstone: Tree Traversal Library

## Goal

Build a compact but comprehensive tree-traversal library on top of a basic `TreeNode`. By the end you'll have all four classic traversals (preorder, inorder, postorder, BFS), a level-grouped BFS, a short-circuit search, a serialize/deserialize round-trip, and a grab bag of tree metrics (depth, node count, leaves, balance). One of the traversals is required to be implemented iteratively (no recursion), to prove the conversion technique from section 5.

## Why it matters

A library like this one is the load-bearing middle layer under a surprising number of real systems: AST walkers, expression evaluators, file-tree crawlers, JSON/YAML transformers, HTML/DOM scrapers. You'll either write one of these in anger someday, or read someone else's and need to understand it. Writing the primitives yourself — as generators where laziness matters, with serialize/deserialize that actually round-trips — is how you build that fluency.

## Node type

`TreeNode` is provided in the starter. Do not modify its shape:

```python
class TreeNode:
    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right
```

Values can be anything — the tests use ints and strings.

## Required API

Implement each of the following in `starter.py`:

- **`preorder(root)`** — generator yielding values in preorder (root, left, right). `None` root yields nothing.
- **`inorder(root)`** — generator yielding values in inorder (left, root, right).
- **`postorder(root)`** — generator yielding values in postorder (left, right, root).
- **`bfs(root)`** — generator yielding values in level order (breadth-first).
- **`bfs_by_level(root)`** — generator yielding a *list of values* per depth level. `list(bfs_by_level(root))` produces `[[values at depth 0], [values at depth 1], ...]`.
- **`find(root, predicate)`** — return the first value matching `predicate` in preorder, or `None` if no match. Must short-circuit — do not walk the tree past the first match.
- **`serialize(root)`** — return a `str` that encodes the tree. Preorder with `None` sentinels is a good shape, but any reversible encoding is fine as long as `deserialize(serialize(root))` produces an equivalent tree.
- **`deserialize(s)`** — inverse of `serialize`. Takes the string returned by `serialize` and reconstructs a tree. Returns `None` for a tree that was itself `None`.
- **`depth(root)`** — the maximum depth of the tree. An empty tree (`None`) has depth 0. A single-node tree has depth 1.
- **`count_nodes(root)`** — total number of non-`None` nodes.
- **`leaves(root)`** — generator yielding the values of all leaf nodes (nodes with no children) in preorder.
- **`is_balanced(root)`** — `True` iff for every node in the tree, `|height(left) - height(right)| <= 1`. Empty trees are balanced.
- **`preorder_iterative(root)`** — same output as `preorder`, but implemented with an explicit stack, no recursion. Used by a test that builds a left-skewed tree 2000 nodes deep — a tree that would blow the default recursion limit in a naive recursive preorder.

## Rules

- Python 3.12+.
- Standard library only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.
- Traversals must be *generators* (use `yield`, not `return` with a list) — several tests check laziness directly.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run through the course runner (which picks up top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the three DFS generators share a skeleton</summary>

Preorder, inorder, and postorder are the same three-line recursive body with the three lines reordered:

```python
yield node.value
yield from fn(node.left)
yield from fn(node.right)
```

Preorder: root, left, right. Inorder: left, root, right. Postorder: left, right, root. Don't re-invent the skeleton; reuse it.

</details>

<details>
<summary>Hint 2 — BFS uses a deque, not a list</summary>

`collections.deque` gives O(1) `append` and O(1) `popleft`. A plain list's `pop(0)` is O(n), which turns an O(n) traversal into O(n^2). For `bfs_by_level`, snapshot `len(queue)` at the top of each outer iteration to freeze one level's size before you start draining it — as the inner loop runs, children get appended to the queue and would otherwise shift your "this level" boundary.

</details>

<details>
<summary>Hint 3 — serialize / deserialize with None sentinels</summary>

A preorder walk of the tree, emitting a sentinel string (e.g. `"#"`) for missing children, uniquely identifies the tree. To deserialize, tokenize the string, then consume tokens recursively: the first token is the root's value (or a sentinel meaning "empty here"); the next tokens are its left subtree (preorder); then the right subtree.

```python
def serialize(root):
    parts = []
    def walk(node):
        if node is None:
            parts.append("#")
            return
        parts.append(str(node.value))
        walk(node.left)
        walk(node.right)
    walk(root)
    return " ".join(parts)
```

For `deserialize`, use an iterator over the tokens and recursively take one token at a time. Be careful with the token type — if your tree holds ints, you'll want to parse each token back to `int` (or detect `#`).

</details>

<details>
<summary>Hint 4 — `find` short-circuits for free</summary>

If `preorder` is a generator:

```python
def find(root, predicate):
    for v in preorder(root):
        if predicate(v):
            return v
    return None
```

That's it. `return v` ends the loop, which means `preorder`'s generator is garbage-collected before it pulls any more nodes — the tree walk stops. No custom early-stop logic needed; the generator protocol does it.

</details>

<details>
<summary>Hint 5 — `is_balanced` efficiently</summary>

The naive version calls a `height` helper at every node: O(n log n) on a balanced tree, O(n^2) on a skewed one. A cleaner version returns height *and* balance status from one walk: recurse, and at each node return `-1` as a sentinel meaning "imbalance found somewhere below; propagate it up and stop computing heights." This keeps the whole check in O(n).

```python
def _check(node):
    if node is None:
        return 0
    left = _check(node.left)
    if left == -1:
        return -1
    right = _check(node.right)
    if right == -1:
        return -1
    if abs(left - right) > 1:
        return -1
    return 1 + max(left, right)
```

Either version passes the tests — the O(n) form is just nicer.

</details>

<details>
<summary>Hint 6 — iterative preorder, the push-order trap</summary>

A Python list used as a stack is LIFO: last pushed pops first. To visit left before right in preorder, push right *first* so left is on top:

```python
stack = [root]
while stack:
    node = stack.pop()
    yield node.value
    if node.right is not None:
        stack.append(node.right)
    if node.left is not None:
        stack.append(node.left)
```

Swapping those two pushes gives you root-right-left instead — a valid traversal, not preorder. Most iterative-traversal bugs are this one.

</details>

## Reference

See the lecture sections for concept refreshers: `../../src/content/modules/18-tree-traversals/`
