# Module 17 Capstone: `FSTree`

## Goal

Build an in-memory filesystem-like tree: `File` leaves with a name and size, `Directory` internal nodes with named children, and an `FSTree` wrapper around a root directory. The tree supports path-based lookup (`"/src/main.py"`), path-based insertion and removal, recursive size computation, an `os.walk`-style iterator, a `find(predicate)` query, membership testing, and pretty-printed display. Parent pointers use `weakref.ref` so the tree has no reference cycles — dropping the root frees every descendant immediately, by refcount alone.

## Why it matters

Filesystem trees are the canonical n-ary recursive structure, and almost every variant you'll build later — DOM trees, expression trees with parent backpointers, scope trees in an interpreter, UI component trees — is a variation on the same pattern. Doing one carefully, including the `weakref` pieces for cycle-safety, is the fastest way to internalize the shape. You'll also see `pathlib`, `os.walk`, `weakref`, and `gc` in a working context rather than as isolated tools.

## Entities

Three classes, all in `starter.py`:

### `File`
- `File(name: str, size: int)` — leaf node.
- Attributes: `name: str`, `size: int`, `parent: Directory | None` (weak, read-only via property).
- `__repr__`: `File('name', size=...)`.

### `Directory`
- `Directory(name: str)` — internal node.
- Attributes: `name: str`, `children: dict[str, File | Directory]`, `parent: Directory | None` (weak, read-only via property).
- `__repr__`: `Directory('name', <N entries>)` where N is the number of direct children.

### `FSTree`
- `FSTree(root: Directory)` — wraps a root directory. All methods take absolute paths beginning with `/`. The root's own name is not part of any path: `/` is the root itself, `/foo` is a child of root named `foo`, `/foo/bar` is a grandchild, etc.

## Paths

- Paths are `"/"`-separated strings beginning with `"/"`. Examples: `"/"`, `"/README.md"`, `"/src/main.py"`.
- `"/"` refers to the root directory itself.
- Path parts must be non-empty (no `"//"` anywhere; no trailing `"/"` except for the root itself).
- You may use `str.split("/")`, or `pathlib.PurePosixPath`, whichever you prefer.

## Methods (all on `FSTree`)

- `add(path: str, node: File | Directory) -> None` — insert `node` at `path`. The parent directory must already exist (raise `KeyError` if it doesn't). The leaf name in `path` must match `node.name` (raise `ValueError` if it doesn't). If a child with that name already exists, overwrite it.
- `get(path: str) -> File | Directory` — look up and return the node at `path`. Raise `KeyError` if the path doesn't exist.
- `remove(path: str) -> File | Directory` — remove the node at `path` and return it. Raise `KeyError` if missing. Removing `"/"` is an error (raise `ValueError`).
- `size() -> int` — total size of all files anywhere in the tree (recursive).
- `walk() -> Iterator[tuple[str, list[str], list[str]]]` — mimics `os.walk`: yields `(dir_path, subdir_names, file_names)` for every directory in the tree, top-down. `dir_path` is the absolute path to the directory (`"/"` for the root, `"/src"` for a direct child, etc.). `subdir_names` and `file_names` are sorted lists of names directly inside that directory.
- `find(predicate: Callable[[File | Directory], bool]) -> Iterator[File | Directory]` — yield every node in the tree (files and directories) for which `predicate(node)` is true, in walk order.
- `__contains__(path: str) -> bool` — `"/foo/bar" in tree` is `True` iff `get("/foo/bar")` would succeed.
- `__repr__` — a multi-line, indented representation of the whole tree (see tests for the exact format).

## Parent pointers (`weakref`)

Every `File` and `Directory` has a `.parent` attribute that is either a `Directory` or `None`. Internally, use `weakref.ref` so the back-edge doesn't create a reference cycle with the parent's `children` dict. The parent of a node is set when the node is inserted (via `add`) and cleared (set to `None`) when the node is removed (via `remove`).

This matters: the tests explicitly verify that deleting an `FSTree` and clearing all external references frees every node under refcounting alone — i.e., without waiting for the cyclic garbage collector. With plain strong parent pointers, that would fail.

## Rules

- Python 3.12+.
- Standard library only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — path parsing</summary>

Write a helper that turns `"/foo/bar/baz"` into `["foo", "bar", "baz"]` and `"/"` into `[]`. Handle the empty-path and malformed cases (`""`, `"foo"`, `"/foo//bar"`) by raising `ValueError`. Every path-taking method funnels through this helper.

</details>

<details>
<summary>Hint 2 — `add` with nested paths</summary>

`add("/a/b/c", node)` requires that `/a` and `/a/b` already exist as directories. Split the path, walk the first `n-1` parts (erroring if any doesn't exist or isn't a `Directory`), then attach `node` under the last name.

</details>

<details>
<summary>Hint 3 — `walk` is top-down and in-order</summary>

```python
def walk(self):
    yield from self._walk(self.root, "/")

def _walk(self, directory, path):
    subdirs = sorted(n for n, c in directory.children.items() if isinstance(c, Directory))
    files = sorted(n for n, c in directory.children.items() if isinstance(c, File))
    yield path, subdirs, files
    for name in subdirs:
        child_path = path + name if path == "/" else path + "/" + name
        yield from self._walk(directory.children[name], child_path)
```

The tricky bit is assembling child paths without double slashes at the root: `/` + `src` should be `/src`, not `//src`.

</details>

<details>
<summary>Hint 4 — weakref parent property</summary>

```python
class Directory:
    def __init__(self, name: str) -> None:
        self.name = name
        self.children: dict[str, File | Directory] = {}
        self._parent_ref: "weakref.ref[Directory] | None" = None

    @property
    def parent(self) -> "Directory | None":
        if self._parent_ref is None:
            return None
        return self._parent_ref()

    def _set_parent(self, parent: "Directory | None") -> None:
        self._parent_ref = weakref.ref(parent) if parent is not None else None
```

Expose `.parent` as read-only from the outside; mutate it only from your own `add`/`remove` code through a private method like `_set_parent`. Do exactly the same on `File`.

</details>

<details>
<summary>Hint 5 — the cycle-safety test uses `gc.disable()`</summary>

The test that verifies no reference cycles do this:

```python
gc.disable()
try:
    tree = FSTree(Directory("root"))
    # ... add nodes, register finalizers ...
    del tree
    assert all_nodes_freed_by_now()
finally:
    gc.enable()
```

With cyclic GC disabled, *only* refcounting can free objects. If your parent pointers were strong, the test would fail because the parent-child cycle would keep every node alive until re-enabling GC. The `weakref.ref` parent pointer is what makes this test pass.

</details>

## Reference

See the lecture for concept refreshers: `../lecture.mdx`
