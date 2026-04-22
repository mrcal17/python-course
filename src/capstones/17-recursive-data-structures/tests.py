from __future__ import annotations

import gc
import weakref

from starter import File, Directory, FSTree


# ---------- helpers ----------

def _make_small_tree() -> FSTree:
    """
    /
      README.md   (file, size=100)
      src/
        main.py   (file, size=200)
        util.py   (file, size=50)
      docs/
        guide.md  (file, size=25)
    """
    tree = FSTree(Directory("root"))
    tree.add("/README.md", File("README.md", 100))
    tree.add("/src", Directory("src"))
    tree.add("/src/main.py", File("main.py", 200))
    tree.add("/src/util.py", File("util.py", 50))
    tree.add("/docs", Directory("docs"))
    tree.add("/docs/guide.md", File("guide.md", 25))
    return tree


# ---------- File and Directory basics ----------

def test_file_has_name_and_size():
    f = File("hello.txt", 42)
    assert f.name == "hello.txt"
    assert f.size == 42


def test_directory_has_name_and_empty_children():
    d = Directory("root")
    assert d.name == "root"
    assert d.children == {}


def test_new_nodes_have_no_parent():
    assert File("x", 0).parent is None
    assert Directory("d").parent is None


# ---------- add + get round-trip ----------

def test_add_then_get_file_at_root():
    tree = FSTree(Directory("root"))
    f = File("a.txt", 10)
    tree.add("/a.txt", f)
    assert tree.get("/a.txt") is f


def test_get_root_returns_root_directory():
    root = Directory("root")
    tree = FSTree(root)
    assert tree.get("/") is root


def test_add_and_get_nested_path():
    tree = FSTree(Directory("root"))
    tree.add("/src", Directory("src"))
    main = File("main.py", 500)
    tree.add("/src/main.py", main)
    assert tree.get("/src/main.py") is main


def test_add_deeply_nested_path():
    tree = FSTree(Directory("root"))
    tree.add("/a", Directory("a"))
    tree.add("/a/b", Directory("b"))
    tree.add("/a/b/c", Directory("c"))
    leaf = File("leaf.txt", 1)
    tree.add("/a/b/c/leaf.txt", leaf)
    assert tree.get("/a/b/c/leaf.txt") is leaf


# ---------- add errors ----------

def test_add_fails_if_parent_missing():
    tree = FSTree(Directory("root"))
    # /missing doesn't exist, so /missing/child has no parent dir
    try:
        tree.add("/missing/child.txt", File("child.txt", 1))
    except KeyError:
        return
    assert False, "expected KeyError"


def test_add_fails_if_name_mismatch():
    tree = FSTree(Directory("root"))
    try:
        tree.add("/foo.txt", File("bar.txt", 1))
    except ValueError:
        return
    assert False, "expected ValueError"


def test_add_overwrites_existing():
    tree = FSTree(Directory("root"))
    tree.add("/x.txt", File("x.txt", 10))
    tree.add("/x.txt", File("x.txt", 999))
    assert tree.get("/x.txt").size == 999


# ---------- get errors ----------

def test_get_missing_path_raises_keyerror():
    tree = FSTree(Directory("root"))
    try:
        tree.get("/a/b/c")
    except KeyError:
        return
    assert False, "expected KeyError"


# ---------- __contains__ ----------

def test_contains_existing_paths():
    tree = _make_small_tree()
    assert "/" in tree
    assert "/README.md" in tree
    assert "/src" in tree
    assert "/src/main.py" in tree


def test_contains_missing_paths():
    tree = _make_small_tree()
    assert "/nope" not in tree
    assert "/src/missing.py" not in tree
    assert "/a/b/c" not in tree


# ---------- remove ----------

def test_remove_file_returns_it_and_deletes():
    tree = _make_small_tree()
    removed = tree.remove("/README.md")
    assert isinstance(removed, File)
    assert removed.name == "README.md"
    assert "/README.md" not in tree


def test_remove_directory_removes_subtree():
    tree = _make_small_tree()
    tree.remove("/src")
    assert "/src" not in tree
    assert "/src/main.py" not in tree
    assert "/src/util.py" not in tree


def test_remove_clears_parent_pointer():
    tree = _make_small_tree()
    f = tree.get("/src/main.py")
    assert f.parent is not None
    tree.remove("/src/main.py")
    assert f.parent is None


def test_remove_missing_path_raises_keyerror():
    tree = FSTree(Directory("root"))
    try:
        tree.remove("/nope")
    except KeyError:
        return
    assert False, "expected KeyError"


def test_remove_root_raises_valueerror():
    tree = _make_small_tree()
    try:
        tree.remove("/")
    except ValueError:
        return
    assert False, "expected ValueError"


# ---------- size() ----------

def test_size_empty_tree():
    tree = FSTree(Directory("root"))
    assert tree.size() == 0


def test_size_nested_tree():
    tree = _make_small_tree()
    # 100 (README) + 200 (main.py) + 50 (util.py) + 25 (guide.md)
    assert tree.size() == 375


def test_size_after_remove():
    tree = _make_small_tree()
    tree.remove("/src/main.py")
    # 375 - 200
    assert tree.size() == 175


# ---------- walk ----------

def test_walk_empty_root():
    tree = FSTree(Directory("root"))
    result = list(tree.walk())
    assert result == [("/", [], [])]


def test_walk_flat_directory():
    tree = FSTree(Directory("root"))
    tree.add("/a.txt", File("a.txt", 1))
    tree.add("/b.txt", File("b.txt", 1))
    result = list(tree.walk())
    assert result == [("/", [], ["a.txt", "b.txt"])]


def test_walk_small_tree_top_down():
    tree = _make_small_tree()
    result = list(tree.walk())
    # top-down: root first, then each subdir in sorted order
    expected = [
        ("/", ["docs", "src"], ["README.md"]),
        ("/docs", [], ["guide.md"]),
        ("/src", [], ["main.py", "util.py"]),
    ]
    assert result == expected


def test_walk_path_assembly_no_double_slashes():
    tree = _make_small_tree()
    paths = [p for p, _, _ in tree.walk()]
    # every path starts with '/' and no path contains '//'
    for p in paths:
        assert p.startswith("/")
        assert "//" not in p


# ---------- find() ----------

def test_find_all_files():
    tree = _make_small_tree()
    files = list(tree.find(lambda n: isinstance(n, File)))
    names = sorted(f.name for f in files)
    assert names == ["README.md", "guide.md", "main.py", "util.py"]


def test_find_large_files():
    tree = _make_small_tree()
    big = list(tree.find(lambda n: isinstance(n, File) and n.size >= 100))
    names = sorted(f.name for f in big)
    assert names == ["README.md", "main.py"]


def test_find_directories():
    tree = _make_small_tree()
    dirs = list(tree.find(lambda n: isinstance(n, Directory)))
    # root + docs + src = 3 directories
    assert len(dirs) == 3


def test_find_no_matches_returns_empty():
    tree = _make_small_tree()
    matches = list(tree.find(lambda n: isinstance(n, File) and n.size > 100000))
    assert matches == []


# ---------- parent pointer integrity ----------

def test_add_sets_parent_on_child():
    tree = FSTree(Directory("root"))
    f = File("x.txt", 1)
    tree.add("/x.txt", f)
    assert f.parent is tree.root


def test_nested_parent_chain():
    tree = FSTree(Directory("root"))
    tree.add("/a", Directory("a"))
    tree.add("/a/b", Directory("b"))
    leaf = File("leaf.txt", 1)
    tree.add("/a/b/leaf.txt", leaf)
    a = tree.get("/a")
    b = tree.get("/a/b")
    assert leaf.parent is b
    assert b.parent is a
    assert a.parent is tree.root
    assert tree.root.parent is None


def test_overwrite_disconnects_old_node_parent():
    tree = FSTree(Directory("root"))
    old = File("x.txt", 1)
    tree.add("/x.txt", old)
    assert old.parent is tree.root
    tree.add("/x.txt", File("x.txt", 999))
    # The old node should no longer claim root as its parent.
    assert old.parent is None


# ---------- cycle-safety / weakref-based parent ----------

def test_parent_is_weakref_does_not_pin_parent_alive():
    """
    If `parent` were a strong reference, dropping the root while keeping the
    child alive would keep the root alive too. With weakref-based parents, the
    root can be freed even while the child is still reachable.
    """
    tree = FSTree(Directory("root"))
    f = File("x.txt", 1)
    tree.add("/x.txt", f)
    # Hold onto f externally; drop everything else.
    root_weak = weakref.ref(tree.root)
    del tree
    gc.collect()
    # The root should now be collected; f.parent should be None (weakref dead).
    assert root_weak() is None
    assert f.parent is None


def test_dropping_tree_frees_all_nodes_without_cyclic_gc():
    """
    The critical cycle-safety test: with the cyclic GC disabled, dropping the
    entire tree must still free every node by refcounting alone. This is what
    weakref-based parent pointers enable.
    """
    freed: list[str] = []

    def _record(name: str) -> None:
        freed.append(name)

    # Build a non-trivial tree and register finalizers on every node.
    tree = FSTree(Directory("root"))
    weakref.finalize(tree.root, _record, "root")

    tree.add("/a", Directory("a"))
    weakref.finalize(tree.get("/a"), _record, "a")

    tree.add("/a/b", Directory("b"))
    weakref.finalize(tree.get("/a/b"), _record, "b")

    tree.add("/a/b/leaf.txt", File("leaf.txt", 1))
    weakref.finalize(tree.get("/a/b/leaf.txt"), _record, "leaf.txt")

    tree.add("/top.txt", File("top.txt", 1))
    weakref.finalize(tree.get("/top.txt"), _record, "top.txt")

    # Disable cyclic GC for the duration of the check: only refcounting may
    # free these objects.
    gc.disable()
    try:
        del tree
        # If any parent pointer is a strong reference, at least one node will
        # remain alive here (held by a child's strong back-edge) and `freed`
        # will be short.
        assert sorted(freed) == ["a", "b", "leaf.txt", "root", "top.txt"]
    finally:
        gc.enable()
