"""
Meta-verifier for the Module 38 capstone.

Run it with:

    python verify.py

It does two things:

  1. Structural check: parses `tests.py` as an AST and asserts that the
     suite satisfies the module's required pytest features:
       - >= 15 `def test_*` functions at module level
       - >= 2 uses of @pytest.mark.parametrize, each with >= 5 rows
       - >= 1 function decorated with @pytest.fixture
       - >= 1 call to unittest.mock.patch or patch.object inside a test
       - >= 1 function decorated with @given (from Hypothesis) and at
         least one `from hypothesis` import line

  2. Runtime check: invokes pytest programmatically on `tests.py` and
     asserts that every discovered test passes.

DO NOT MODIFY THIS FILE. The checkpoints are the deliverable's
acceptance criteria. Edit `tests.py` until `python verify.py` prints
"ALL CHECKS PASSED".
"""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path
from typing import Iterable

HERE = Path(__file__).parent
TESTS_PY = HERE / "tests.py"


# ---------- AST helpers ----------

def _decorator_matches(dec: ast.expr, expected: tuple[str, ...]) -> bool:
    """
    Return True if `dec` is a call or attribute chain whose dotted name
    ends with `expected`. e.g. expected=('pytest','fixture') matches
    `@pytest.fixture`, `@pytest.fixture(scope="module")`, and bare names
    after `from pytest import fixture` (matches just ('fixture',)).
    """
    node = dec.func if isinstance(dec, ast.Call) else dec
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    parts.reverse()
    return tuple(parts[-len(expected):]) == expected or (
        len(expected) == 1 and tuple(parts) == expected
    )


def _collect_test_functions(tree: ast.Module) -> list[ast.FunctionDef]:
    return [
        n for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
    ]


def _collect_decorated(tree: ast.Module, expected: tuple[str, ...]) -> list[ast.FunctionDef]:
    out: list[ast.FunctionDef] = []
    for n in tree.body:
        if isinstance(n, ast.FunctionDef):
            for d in n.decorator_list:
                if _decorator_matches(d, expected):
                    out.append(n)
                    break
    return out


def _parametrize_row_counts(tree: ast.Module) -> list[int]:
    """For each @pytest.mark.parametrize decorator found, return its row count."""
    counts: list[int] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef):
            for d in n.decorator_list:
                if not isinstance(d, ast.Call):
                    continue
                if not _decorator_matches(d, ("pytest", "mark", "parametrize")) \
                        and not _decorator_matches(d, ("mark", "parametrize")) \
                        and not _decorator_matches(d, ("parametrize",)):
                    continue
                if len(d.args) < 2:
                    continue
                rows = d.args[1]
                if isinstance(rows, (ast.List, ast.Tuple)):
                    counts.append(len(rows.elts))
    return counts


def _has_hypothesis_import(tree: ast.Module) -> bool:
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and (n.module or "").startswith("hypothesis"):
            return True
        if isinstance(n, ast.Import):
            for alias in n.names:
                if alias.name.startswith("hypothesis"):
                    return True
    return False


def _has_patch_call(tree: ast.Module) -> bool:
    """Look for `patch(...)`, `mock.patch(...)`, `unittest.mock.patch(...)`,
    or the `.object` variants — anywhere in the file."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            node = n.func
            parts: list[str] = []
            while isinstance(node, ast.Attribute):
                parts.append(node.attr)
                node = node.value
            if isinstance(node, ast.Name):
                parts.append(node.id)
            parts.reverse()
            tail = tuple(parts[-2:]) if len(parts) >= 2 else tuple(parts)
            if parts and (parts[-1] == "patch" or tail == ("patch", "object")):
                return True
    return False


# ---------- Checks ----------

def check_structure() -> list[str]:
    """Return a list of failure messages (empty list = all checks passed)."""
    failures: list[str] = []

    if not TESTS_PY.exists():
        return [f"tests.py not found at {TESTS_PY}"]

    source = TESTS_PY.read_text(encoding="utf-8")
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return [f"tests.py has a SyntaxError: {e}"]

    # [1] >= 15 test functions
    tests = _collect_test_functions(tree)
    if len(tests) < 15:
        failures.append(
            f"[1] need at least 15 def test_* functions at module level; found {len(tests)}"
        )

    # [2] >= 2 parametrize decorators, each with >= 5 rows
    row_counts = _parametrize_row_counts(tree)
    big_enough = [c for c in row_counts if c >= 5]
    if len(big_enough) < 2:
        failures.append(
            f"[2] need >= 2 @pytest.mark.parametrize decorators each with >= 5 rows; "
            f"found row counts {row_counts}"
        )

    # [3] >= 1 function decorated with @pytest.fixture
    fixtures = _collect_decorated(tree, ("pytest", "fixture"))
    fixtures += [
        f for f in _collect_decorated(tree, ("fixture",))
        if f not in fixtures
    ]
    if len(fixtures) < 1:
        failures.append(
            "[3] need at least one function decorated with @pytest.fixture"
        )

    # [4] >= 1 use of patch / patch.object
    if not _has_patch_call(tree):
        failures.append(
            "[4] need at least one call to unittest.mock.patch (or patch.object) "
            "to isolate a dependency (hint: fetch_title's urlopen)"
        )

    # [5] >= 1 @given decorator and a hypothesis import
    given_tests = _collect_decorated(tree, ("given",))
    if not given_tests:
        failures.append("[5] need at least one test decorated with @given(...) from Hypothesis")
    if not _has_hypothesis_import(tree):
        failures.append("[5] need an import from hypothesis (e.g. `from hypothesis import given, strategies as st`)")

    return failures


def run_pytest() -> tuple[int, str]:
    """Invoke pytest programmatically on tests.py. Returns (exit_code, output)."""
    cmd = [sys.executable, "-m", "pytest", str(TESTS_PY), "-v", "--tb=short"]
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(HERE))
    return proc.returncode, (proc.stdout + proc.stderr)


# ---------- CLI ----------

def main() -> int:
    print("=" * 60)
    print("MODULE 38 CAPSTONE — VERIFY")
    print("=" * 60)

    print("\n[1/2] Structural checks on tests.py ...\n")
    failures = check_structure()
    if failures:
        print("STRUCTURAL CHECKS FAILED:")
        for f in failures:
            print(f"  - {f}")
        print("\nFix the above and re-run.")
        return 1
    print("  structural checks OK")

    print("\n[2/2] Running pytest on tests.py ...\n")
    rc, output = run_pytest()
    # Stream a slice of output for visibility
    tail = "\n".join(output.splitlines()[-30:])
    print(tail)
    if rc != 0:
        print(f"\nPYTEST FAILED (exit code {rc}). Fix failing tests and re-run.")
        return 1

    print("\n" + "=" * 60)
    print("ALL CHECKS PASSED")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
