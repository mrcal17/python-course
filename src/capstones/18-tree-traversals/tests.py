from __future__ import annotations

from starter import (
    TreeNode,
    bfs,
    bfs_by_level,
    count_nodes,
    depth,
    deserialize,
    find,
    inorder,
    is_balanced,
    leaves,
    postorder,
    preorder,
    preorder_iterative,
    serialize,
)


# ---------- Small fixtures (plain helpers, reconstructed per test) ----------


def _small_tree() -> TreeNode:
    #       1
    #      / \
    #     2   3
    #    / \   \
    #   4   5   6
    return TreeNode(1,
        TreeNode(2, TreeNode(4), TreeNode(5)),
        TreeNode(3, None, TreeNode(6)))


def _bst() -> TreeNode:
    #       5
    #      / \
    #     3   8
    #    / \   \
    #   1   4   9
    return TreeNode(5,
        TreeNode(3, TreeNode(1), TreeNode(4)),
        TreeNode(8, None, TreeNode(9)))


def _right_skewed(n: int) -> TreeNode:
    """Right-skewed chain of n nodes: values 1..n, each node's right is the next."""
    root = TreeNode(n)
    for v in range(n - 1, 0, -1):
        root = TreeNode(v, None, root)
    return root


def _left_skewed(n: int) -> TreeNode:
    """Left-skewed chain of n nodes: values 1..n, each node's left is the next."""
    root = TreeNode(n)
    for v in range(n - 1, 0, -1):
        root = TreeNode(v, root, None)
    return root


def _structural_equal(a: TreeNode | None, b: TreeNode | None) -> bool:
    """Compare two trees by value and shape, independent of the student's serialize."""
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    return (
        a.value == b.value
        and _structural_equal(a.left, b.left)
        and _structural_equal(a.right, b.right)
    )


# ---------- preorder ----------


def test_preorder_small_tree():
    assert list(preorder(_small_tree())) == [1, 2, 4, 5, 3, 6]


def test_preorder_empty_and_single():
    assert list(preorder(None)) == []
    assert list(preorder(TreeNode(42))) == [42]


def test_preorder_is_generator_lazy():
    # A SpyNode records each time its .value is read, so we can prove that
    # pulling only two values from the generator reads only two .value attrs.
    visits: list[int] = []

    class SpyNode(TreeNode):
        @property  # type: ignore[override]
        def value(self):
            visits.append(self._v)
            return self._v

        @value.setter
        def value(self, v):
            self._v = v

    root = SpyNode(1, SpyNode(2, SpyNode(4), SpyNode(5)), SpyNode(3))
    gen = preorder(root)
    first = next(gen)
    second = next(gen)
    assert first == 1 and second == 2
    # Only two values pulled — only the first two nodes' .value should have been read.
    # (Not nodes 4, 5, or 3.)
    assert visits == [1, 2]


# ---------- inorder ----------


def test_inorder_small_tree():
    assert list(inorder(_small_tree())) == [4, 2, 5, 1, 3, 6]


def test_inorder_bst_is_sorted():
    assert list(inorder(_bst())) == [1, 3, 4, 5, 8, 9]


def test_inorder_empty_and_single():
    assert list(inorder(None)) == []
    assert list(inorder(TreeNode(7))) == [7]


# ---------- postorder ----------


def test_postorder_small_tree():
    assert list(postorder(_small_tree())) == [4, 5, 2, 6, 3, 1]


def test_postorder_root_last_and_empty():
    assert list(postorder(_small_tree()))[-1] == 1
    assert list(postorder(None)) == []


# ---------- bfs ----------


def test_bfs_small_tree():
    assert list(bfs(_small_tree())) == [1, 2, 3, 4, 5, 6]


def test_bfs_empty_and_right_skewed():
    assert list(bfs(None)) == []
    assert list(bfs(_right_skewed(5))) == [1, 2, 3, 4, 5]


# ---------- bfs_by_level ----------


def test_bfs_by_level_small_tree():
    assert list(bfs_by_level(_small_tree())) == [[1], [2, 3], [4, 5, 6]]


def test_bfs_by_level_edge_cases():
    assert list(bfs_by_level(None)) == []
    assert list(bfs_by_level(TreeNode(42))) == [[42]]
    # Number of levels == tree depth.
    assert len(list(bfs_by_level(_small_tree()))) == depth(_small_tree())


# ---------- find ----------


def test_find_returns_first_preorder_match():
    # Preorder of _small_tree: 1, 2, 4, 5, 3, 6. First value > 3 is 4.
    assert find(_small_tree(), lambda v: v > 3) == 4


def test_find_returns_none_when_absent():
    assert find(_small_tree(), lambda v: v > 100) is None
    assert find(None, lambda v: True) is None


def test_find_short_circuits():
    # Wrap the predicate to count visits; find must stop at first match.
    visited: list[int] = []

    def pred(v):
        visited.append(v)
        return v == 2

    find(_small_tree(), pred)
    # Preorder visits 1, 2 before anything deeper; find must stop here.
    assert visited == [1, 2]


# ---------- serialize / deserialize ----------


def test_serialize_returns_str():
    assert isinstance(serialize(_small_tree()), str)


def test_serialize_deserialize_small_tree():
    t = _small_tree()
    assert _structural_equal(deserialize(serialize(t)), t)


def test_serialize_deserialize_bst_and_single():
    for t in (_bst(), TreeNode(42)):
        assert _structural_equal(deserialize(serialize(t)), t)


def test_serialize_deserialize_right_skewed():
    t = _right_skewed(10)
    assert _structural_equal(deserialize(serialize(t)), t)


def test_serialize_deserialize_empty():
    assert deserialize(serialize(None)) is None


# ---------- depth ----------


def test_depth_small_tree_and_edges():
    assert depth(None) == 0
    assert depth(TreeNode(1)) == 1
    assert depth(_small_tree()) == 3


def test_depth_skewed():
    assert depth(_left_skewed(50)) == 50


# ---------- count_nodes ----------


def test_count_nodes():
    assert count_nodes(None) == 0
    assert count_nodes(TreeNode("x")) == 1
    assert count_nodes(_small_tree()) == 6


# ---------- leaves ----------


def test_leaves_small_tree():
    # Leaves of _small_tree in preorder: 4, 5, 6.
    assert list(leaves(_small_tree())) == [4, 5, 6]


def test_leaves_edge_cases():
    assert list(leaves(None)) == []
    # A single node is itself a leaf.
    assert list(leaves(TreeNode(7))) == [7]


# ---------- is_balanced ----------


def test_is_balanced_balanced_cases():
    assert is_balanced(None) is True
    assert is_balanced(_small_tree()) is True


def test_is_balanced_root_imbalance():
    # Left-skewed chain of 4 nodes: root has left-height 3, right-height 0.
    assert is_balanced(_left_skewed(4)) is False


def test_is_balanced_subtree_imbalance():
    # Root is locally "balanced" (left subtree has depth 3, right has depth 1 -> still fails),
    # the point is to trigger the recursive check propagating from a sub-subtree.
    #         1
    #        / \
    #       2   3
    #      /
    #     4
    #    /
    #   5
    t = TreeNode(1,
        TreeNode(2, TreeNode(4, TreeNode(5)), None),
        TreeNode(3))
    assert is_balanced(t) is False


# ---------- preorder_iterative ----------


def test_preorder_iterative_matches_recursive_small():
    assert list(preorder_iterative(_small_tree())) == list(preorder(_small_tree()))


def test_preorder_iterative_empty():
    assert list(preorder_iterative(None)) == []


def test_preorder_iterative_deep_left_skewed():
    # 2000 nodes deep — would blow CPython's default recursion limit in a
    # naive recursive preorder. preorder_iterative must not recurse.
    n = 2000
    expected = list(range(1, n + 1))
    assert list(preorder_iterative(_left_skewed(n))) == expected
