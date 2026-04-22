from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any


class TreeNode:
    def __init__(self, value: Any, left: "TreeNode | None" = None, right: "TreeNode | None" = None) -> None:
        self.value = value
        self.left = left
        self.right = right


def preorder(root: TreeNode | None) -> Iterator[Any]:
    """Yield values in preorder: root, left, right.

    Must be a generator (use `yield`). None root yields nothing.
    """
    raise NotImplementedError


def inorder(root: TreeNode | None) -> Iterator[Any]:
    """Yield values in inorder: left, root, right."""
    raise NotImplementedError


def postorder(root: TreeNode | None) -> Iterator[Any]:
    """Yield values in postorder: left, right, root."""
    raise NotImplementedError


def bfs(root: TreeNode | None) -> Iterator[Any]:
    """Yield values in level order (breadth-first)."""
    raise NotImplementedError


def bfs_by_level(root: TreeNode | None) -> Iterator[list[Any]]:
    """Yield one list per depth level, in top-down order.

    list(bfs_by_level(root)) == [[depth-0 values], [depth-1 values], ...]
    """
    raise NotImplementedError


def find(root: TreeNode | None, predicate: Callable[[Any], bool]) -> Any:
    """Return the first value in preorder that satisfies `predicate`, else None.

    Must short-circuit: do not continue walking after the first match.
    """
    raise NotImplementedError


def serialize(root: TreeNode | None) -> str:
    """Return a string encoding of the tree.

    Any reversible encoding is fine as long as deserialize(serialize(t))
    produces a tree equivalent to `t`.
    """
    raise NotImplementedError


def deserialize(s: str) -> TreeNode | None:
    """Inverse of serialize. Returns None for a tree that was itself None."""
    raise NotImplementedError


def depth(root: TreeNode | None) -> int:
    """Return the maximum depth of the tree.

    Empty tree has depth 0. Single-node tree has depth 1.
    """
    raise NotImplementedError


def count_nodes(root: TreeNode | None) -> int:
    """Return the total number of non-None nodes in the tree."""
    raise NotImplementedError


def leaves(root: TreeNode | None) -> Iterator[Any]:
    """Yield the values of all leaf nodes, in preorder.

    A leaf is a node with no children (both left and right are None).
    """
    raise NotImplementedError


def is_balanced(root: TreeNode | None) -> bool:
    """Return True iff for every node, |height(left) - height(right)| <= 1.

    Empty tree is balanced.
    """
    raise NotImplementedError


def preorder_iterative(root: TreeNode | None) -> Iterator[Any]:
    """Same output as preorder, but implemented with an explicit stack.

    Must not use recursion. Must handle trees deeper than Python's default
    recursion limit (tested with a 2000-node left-skewed chain).
    """
    raise NotImplementedError
