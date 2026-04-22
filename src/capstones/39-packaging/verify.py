"""
Module 39 Capstone: verification harness.

Immutable. Do not modify.

Runs two kinds of checks against the capstone source tree:

1. Static checks: parses pyproject.toml and AST-inspects src/example_pkg/cli.py
   to verify shape before anything is built.

2. Build + install checks: in a temporary directory, copies the source tree,
   invokes `python -m build` to produce a wheel, then creates a fresh venv,
   `pip install`s the wheel into it, runs the `example` CLI command, and
   verifies its output. The venv is torn down after the run.

The build/install phase requires `build` and `hatchling` to be available to
the Python interpreter running verify.py.

Run:    python verify.py
"""

from __future__ import annotations

import ast
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import textwrap
import tomllib
import traceback
import venv


CAPSTONE_ROOT = pathlib.Path(__file__).resolve().parent
PYPROJECT_PATH = CAPSTONE_ROOT / "pyproject.toml"
PKG_DIR = CAPSTONE_ROOT / "src" / "example_pkg"
CLI_PATH = PKG_DIR / "cli.py"
INIT_PATH = PKG_DIR / "__init__.py"
TESTS_DIR = CAPSTONE_ROOT / "tests"

DIST_NAME = "example-pkg-courseXX"
DIST_NAME_NORMALIZED = DIST_NAME.replace("-", "_")
EXPECTED_GREETING = "hello from example-pkg"
EXPECTED_VERSION = "0.1.0"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_pyproject() -> dict:
    if not PYPROJECT_PATH.exists():
        raise AssertionError(f"pyproject.toml missing at {PYPROJECT_PATH}")
    return tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))


def _load_cli_ast() -> ast.Module:
    if not CLI_PATH.exists():
        raise AssertionError(f"src/example_pkg/cli.py missing at {CLI_PATH}")
    return ast.parse(CLI_PATH.read_text(encoding="utf-8"))


def _top_level_names(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    names.add(t.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return names


def _source(tree: ast.Module) -> str:
    return CLI_PATH.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Static tests: pyproject.toml
# ---------------------------------------------------------------------------

def test_pyproject_exists():
    assert PYPROJECT_PATH.exists(), "create a pyproject.toml at the capstone root"


def test_pyproject_parses_as_toml():
    # Raises tomllib.TOMLDecodeError on malformed TOML; let it propagate.
    _load_pyproject()


def test_pyproject_has_build_system_table():
    data = _load_pyproject()
    assert "build-system" in data, "missing [build-system] table"


def test_build_system_requires_hatchling():
    data = _load_pyproject()
    requires = data["build-system"].get("requires", [])
    assert any(r.lower().startswith("hatchling") for r in requires), (
        f"[build-system].requires must include hatchling; got {requires}"
    )


def test_build_system_backend_is_hatchling():
    data = _load_pyproject()
    backend = data["build-system"].get("build-backend")
    assert backend == "hatchling.build", (
        f"[build-system].build-backend must be 'hatchling.build'; got {backend!r}"
    )


def test_project_table_exists():
    data = _load_pyproject()
    assert "project" in data, "missing [project] table"


def test_project_name_matches():
    data = _load_pyproject()
    name = data["project"].get("name")
    assert name == DIST_NAME, f"[project].name must be {DIST_NAME!r}; got {name!r}"


def test_project_version_matches():
    data = _load_pyproject()
    version = data["project"].get("version")
    assert version == EXPECTED_VERSION, (
        f"[project].version must be {EXPECTED_VERSION!r}; got {version!r}"
    )


def test_project_requires_python():
    data = _load_pyproject()
    rp = data["project"].get("requires-python", "")
    assert rp.replace(" ", "").startswith(">=3.10") or rp.replace(" ", "") == ">=3.10", (
        f"[project].requires-python must be '>=3.10'; got {rp!r}"
    )


def test_project_scripts_entry_point():
    data = _load_pyproject()
    scripts = data["project"].get("scripts", {})
    assert "example" in scripts, (
        "[project.scripts] must declare an entry point named 'example'"
    )
    assert scripts["example"] == "example_pkg.cli:main", (
        f"[project.scripts].example must be 'example_pkg.cli:main'; got {scripts['example']!r}"
    )


def test_project_optional_dependencies_dev_has_pytest():
    data = _load_pyproject()
    extras = data["project"].get("optional-dependencies", {})
    assert "dev" in extras, "[project.optional-dependencies] must define a 'dev' group"
    dev = extras["dev"]
    assert any(d.lower().startswith("pytest") for d in dev), (
        f"[project.optional-dependencies].dev must include pytest; got {dev}"
    )


# ---------------------------------------------------------------------------
# Static tests: source layout
# ---------------------------------------------------------------------------

def test_src_example_pkg_directory_exists():
    assert PKG_DIR.is_dir(), f"expected package directory at {PKG_DIR}"


def test_init_exists():
    assert INIT_PATH.exists(), f"expected {INIT_PATH} (empty file is fine)"


def test_cli_module_exists():
    assert CLI_PATH.exists(), f"expected {CLI_PATH}"


def test_cli_module_parses():
    # Raises SyntaxError on broken Python; let it propagate.
    _load_cli_ast()


def test_cli_has_main_function():
    tree = _load_cli_ast()
    assert "main" in _top_level_names(tree), (
        "cli.py must define a top-level function called main"
    )


def test_main_is_callable_no_required_args():
    tree = _load_cli_ast()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "main":
            # args.args = positional, args.defaults = defaults for last N positional
            positional = node.args.args
            defaults = node.args.defaults
            required_positional = len(positional) - len(defaults)
            assert required_positional == 0, (
                "main() should be callable with no arguments "
                "(all positional params need defaults)"
            )
            return
    raise AssertionError("no main function found")


def test_cli_uses_importlib_metadata():
    source = CLI_PATH.read_text(encoding="utf-8")
    assert "importlib.metadata" in source or "from importlib import metadata" in source, (
        "cli.py must read the version via importlib.metadata.version, "
        "not hard-code a version string"
    )


def test_cli_passes_distribution_name_to_version_lookup():
    source = CLI_PATH.read_text(encoding="utf-8")
    assert DIST_NAME in source, (
        f"cli.py must pass the distribution name {DIST_NAME!r} to importlib.metadata.version"
    )


def test_cli_does_not_hardcode_version_literal():
    source = CLI_PATH.read_text(encoding="utf-8")
    # Reject a bare literal version match like "0.1.0" in the source.
    # (Allow it inside importlib.metadata.version(...) -- but that's the dist name,
    # which doesn't contain "0.1.0".)
    assert f'"{EXPECTED_VERSION}"' not in source and f"'{EXPECTED_VERSION}'" not in source, (
        f"cli.py contains a hard-coded {EXPECTED_VERSION!r} literal; "
        "read the version from importlib.metadata.version instead"
    )


def test_tests_directory_exists():
    assert TESTS_DIR.is_dir(), "create a tests/ directory with at least one test_*.py file"


def test_tests_has_at_least_one_test_file():
    files = list(TESTS_DIR.glob("test_*.py"))
    assert files, "tests/ must contain at least one test_*.py file"


def test_tests_define_at_least_three_test_functions():
    files = list(TESTS_DIR.glob("test_*.py"))
    total = 0
    for f in files:
        try:
            tree = ast.parse(f.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                total += 1
    assert total >= 3, f"need at least 3 test_* functions across tests/; found {total}"


# ---------------------------------------------------------------------------
# Build + install tests
# ---------------------------------------------------------------------------

def _venv_python(venv_dir: pathlib.Path) -> pathlib.Path:
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def _venv_cmd(venv_dir: pathlib.Path, name: str) -> pathlib.Path:
    if os.name == "nt":
        return venv_dir / "Scripts" / f"{name}.exe"
    return venv_dir / "bin" / name


# Module-level cache so we only build + install once across the many tests that
# need the wheel. Populated lazily by _ensure_built_and_installed().
_STATE: dict = {"built": False, "install": None, "error": None}


def _ensure_built_and_installed() -> dict:
    """Build the wheel in a temp copy of the source tree and install it
    into a fresh venv. Return a dict with paths. Cached."""
    if _STATE["built"]:
        if _STATE["error"]:
            raise _STATE["error"]
        return _STATE["install"]

    try:
        workroot = pathlib.Path(tempfile.mkdtemp(prefix="cap39_"))
        src_copy = workroot / "src_copy"
        # Copy everything except dist/, build/, .venv/, __pycache__/
        def _ignore(dir_name, names):
            drop = set()
            for n in names:
                if n in {"dist", "build", ".venv", "__pycache__", ".pytest_cache"}:
                    drop.add(n)
            return drop
        shutil.copytree(CAPSTONE_ROOT, src_copy, ignore=_ignore)

        # Build
        build_result = subprocess.run(
            [sys.executable, "-m", "build", "--wheel", str(src_copy)],
            capture_output=True,
            text=True,
        )
        if build_result.returncode != 0:
            raise AssertionError(
                "python -m build failed:\n"
                f"--- stdout ---\n{build_result.stdout}\n"
                f"--- stderr ---\n{build_result.stderr}\n"
            )
        dist_dir = src_copy / "dist"
        wheels = list(dist_dir.glob("*.whl"))
        if not wheels:
            raise AssertionError(
                f"no .whl file produced in {dist_dir}; "
                f"dist/ contents: {list(dist_dir.iterdir()) if dist_dir.exists() else 'missing'}"
            )
        wheel = wheels[0]

        # Fresh venv
        venv_dir = workroot / "v"
        venv.create(venv_dir, with_pip=True, clear=True)
        vpy = _venv_python(venv_dir)
        assert vpy.exists(), f"venv python not found at {vpy}"

        # Install the wheel
        install_result = subprocess.run(
            [str(vpy), "-m", "pip", "install", "--quiet", "--force-reinstall", str(wheel)],
            capture_output=True,
            text=True,
        )
        if install_result.returncode != 0:
            raise AssertionError(
                "pip install of built wheel failed:\n"
                f"--- stdout ---\n{install_result.stdout}\n"
                f"--- stderr ---\n{install_result.stderr}\n"
            )

        state = {
            "workroot": workroot,
            "src_copy": src_copy,
            "wheel": wheel,
            "venv_dir": venv_dir,
            "venv_python": vpy,
            "example_cmd": _venv_cmd(venv_dir, "example"),
        }
        _STATE["install"] = state
        _STATE["built"] = True
        return state
    except Exception as e:
        _STATE["built"] = True
        _STATE["error"] = e
        raise


def test_build_produces_wheel():
    state = _ensure_built_and_installed()
    assert state["wheel"].exists(), f"wheel not at {state['wheel']}"


def test_wheel_filename_contains_distribution_name():
    state = _ensure_built_and_installed()
    # Wheel names normalize '-' to '_' in the distribution portion.
    assert DIST_NAME_NORMALIZED in state["wheel"].name, (
        f"wheel name {state['wheel'].name!r} does not contain "
        f"normalized distribution name {DIST_NAME_NORMALIZED!r}"
    )


def test_wheel_filename_contains_version():
    state = _ensure_built_and_installed()
    assert EXPECTED_VERSION in state["wheel"].name, (
        f"wheel name {state['wheel'].name!r} does not contain version {EXPECTED_VERSION!r}"
    )


def test_wheel_is_pure_python():
    state = _ensure_built_and_installed()
    # Pure-python wheels have 'py3-none-any' in the filename.
    assert "py3-none-any" in state["wheel"].name or "py3.none.any" in state["wheel"].name, (
        f"expected a pure-python wheel (py3-none-any); got {state['wheel'].name!r}"
    )


def test_installed_package_importable_in_fresh_venv():
    state = _ensure_built_and_installed()
    r = subprocess.run(
        [str(state["venv_python"]), "-c", "import example_pkg; print('ok')"],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, f"import example_pkg failed:\n{r.stderr}"
    assert "ok" in r.stdout


def test_installed_package_has_cli_module():
    state = _ensure_built_and_installed()
    r = subprocess.run(
        [str(state["venv_python"]), "-c", "from example_pkg.cli import main; print('ok')"],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, f"from example_pkg.cli import main failed:\n{r.stderr}"


def test_installed_metadata_reports_correct_version():
    state = _ensure_built_and_installed()
    r = subprocess.run(
        [str(state["venv_python"]), "-c",
         f"from importlib.metadata import version; print(version({DIST_NAME!r}))"],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, f"importlib.metadata lookup failed:\n{r.stderr}"
    assert r.stdout.strip() == EXPECTED_VERSION, (
        f"importlib.metadata.version({DIST_NAME!r}) = {r.stdout.strip()!r}, "
        f"expected {EXPECTED_VERSION!r}"
    )


def test_example_command_exists_on_path():
    state = _ensure_built_and_installed()
    assert state["example_cmd"].exists(), (
        f"expected shim script at {state['example_cmd']}; "
        "is the [project.scripts] entry 'example = \"example_pkg.cli:main\"' correct?"
    )


def test_example_command_runs_successfully():
    state = _ensure_built_and_installed()
    r = subprocess.run(
        [str(state["example_cmd"])],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, (
        f"example command exited with {r.returncode}\n"
        f"--- stdout ---\n{r.stdout}\n--- stderr ---\n{r.stderr}\n"
    )


def test_example_command_prints_greeting():
    state = _ensure_built_and_installed()
    r = subprocess.run(
        [str(state["example_cmd"])],
        capture_output=True, text=True,
    )
    assert EXPECTED_GREETING in r.stdout, (
        f"expected substring {EXPECTED_GREETING!r} in stdout; got {r.stdout!r}"
    )


def test_example_command_prints_version():
    state = _ensure_built_and_installed()
    r = subprocess.run(
        [str(state["example_cmd"])],
        capture_output=True, text=True,
    )
    assert EXPECTED_VERSION in r.stdout, (
        f"expected version {EXPECTED_VERSION!r} in stdout; got {r.stdout!r}"
    )


def test_calling_main_directly_in_fresh_venv_matches_cli_output():
    state = _ensure_built_and_installed()
    r_cli = subprocess.run(
        [str(state["example_cmd"])],
        capture_output=True, text=True,
    )
    r_main = subprocess.run(
        [str(state["venv_python"]), "-c",
         "from example_pkg.cli import main; main()"],
        capture_output=True, text=True,
    )
    assert r_cli.returncode == 0 and r_main.returncode == 0
    # They should print the same thing (allowing for trailing newline diffs).
    assert r_cli.stdout.strip() == r_main.stdout.strip(), (
        f"CLI output: {r_cli.stdout!r}; direct main() output: {r_main.stdout!r}"
    )


def test_main_returns_zero_or_none():
    state = _ensure_built_and_installed()
    r = subprocess.run(
        [str(state["venv_python"]), "-c",
         "from example_pkg.cli import main; rc = main(); "
         "import sys; sys.exit(0 if rc in (0, None) else 1)"],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, (
        f"main() must return 0 or None (success); got nonzero exit\n"
        f"stderr: {r.stderr}"
    )


def test_dist_info_metadata_has_entry_point():
    state = _ensure_built_and_installed()
    # Look up entry_points metadata via importlib.metadata.
    r = subprocess.run(
        [str(state["venv_python"]), "-c", textwrap.dedent(f"""
            from importlib.metadata import entry_points
            eps = entry_points(group='console_scripts')
            names = [ep.name for ep in eps]
            print('example' in names)
        """)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr
    assert "True" in r.stdout, (
        "the 'example' console_scripts entry point is not registered; "
        "check [project.scripts] in pyproject.toml"
    )


def test_dist_info_metadata_name_and_version():
    state = _ensure_built_and_installed()
    r = subprocess.run(
        [str(state["venv_python"]), "-c", textwrap.dedent(f"""
            from importlib.metadata import metadata
            md = metadata({DIST_NAME!r})
            print(md['Name'])
            print(md['Version'])
        """)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr
    lines = r.stdout.strip().splitlines()
    assert len(lines) >= 2, f"unexpected metadata output: {r.stdout!r}"
    # PEP 503 allows name normalization in the wheel; accept either form.
    assert lines[0].lower().replace("_", "-") == DIST_NAME.lower(), (
        f"metadata Name = {lines[0]!r}, expected {DIST_NAME!r}"
    )
    assert lines[1] == EXPECTED_VERSION


# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------

def _cleanup():
    state = _STATE.get("install")
    if state and "workroot" in state:
        shutil.rmtree(state["workroot"], ignore_errors=True)


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

def _collect_tests():
    return [
        (name, fn)
        for name, fn in globals().items()
        if name.startswith("test_") and callable(fn)
    ]


def main() -> int:
    tests = _collect_tests()
    passed = 0
    failed: list[tuple[str, str]] = []
    for name, fn in tests:
        try:
            fn()
            passed += 1
            print(f"  ok  {name}")
        except AssertionError as e:
            failed.append((name, str(e)))
            print(f"FAIL  {name}: {e}")
        except Exception as e:
            failed.append((name, f"{type(e).__name__}: {e}"))
            print(f"FAIL  {name}: {type(e).__name__}: {e}")
            traceback.print_exc()

    _cleanup()

    print()
    print(f"{passed}/{len(tests)} tests passed")
    if failed:
        print()
        print("Failures:")
        for name, msg in failed:
            print(f"  - {name}: {msg}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
