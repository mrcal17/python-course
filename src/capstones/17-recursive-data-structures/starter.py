from __future__ import annotations
import weakref
from typing import Callable, Iterator


class File:
    """A leaf node: a file with a name and a size."""

    def __init__(self, name: str, size: int) -> None:
        self.name: str = name
        self.size: int = size
        self._parent_ref: "weakref.ref[Directory] | None" = None

    @property
    def parent(self) -> "Directory | None":
        raise NotImplementedError

    def _set_parent(self, parent: "Directory | None") -> None:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


class Directory:
    """An internal node: a directory with named children (files and subdirectories)."""

    def __init__(self, name: str) -> None:
        self.name: str = name
        self.children: dict[str, File | Directory] = {}
        self._parent_ref: "weakref.ref[Directory] | None" = None

    @property
    def parent(self) -> "Directory | None":
        raise NotImplementedError

    def _set_parent(self, parent: "Directory | None") -> None:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


class FSTree:
    """An in-memory filesystem-like tree. All paths are absolute, '/'-separated,
    and begin with '/'. The root's own name is not part of any path: '/' refers
    to the root itself, '/foo' refers to a child of the root named 'foo'.
    """

    def __init__(self, root: Directory) -> None:
        self.root: Directory = root

    # ---------- path parsing helpers ----------

    def _parts(self, path: str) -> list[str]:
        """Turn '/a/b/c' into ['a', 'b', 'c']; '/' into []. Raise ValueError on malformed."""
        raise NotImplementedError

    # ---------- core operations ----------

    def add(self, path: str, node: File | Directory) -> None:
        """Insert `node` at `path`. Parent directory must exist. Overwrites on collision."""
        raise NotImplementedError

    def get(self, path: str) -> File | Directory:
        """Look up the node at `path`. Raise KeyError if missing."""
        raise NotImplementedError

    def remove(self, path: str) -> File | Directory:
        """Remove the node at `path` and return it. Raise KeyError if missing.
        Removing '/' is an error (ValueError)."""
        raise NotImplementedError

    def size(self) -> int:
        """Total recursive size of all files in the tree."""
        raise NotImplementedError

    def walk(self) -> Iterator[tuple[str, list[str], list[str]]]:
        """Yield (dir_path, sorted_subdirs, sorted_files) for every directory, top-down."""
        raise NotImplementedError

    def find(self, predicate: Callable[[File | Directory], bool]) -> Iterator[File | Directory]:
        """Yield every node (file or directory) for which `predicate(node)` is true, in walk order."""
        raise NotImplementedError

    def __contains__(self, path: str) -> bool:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError
