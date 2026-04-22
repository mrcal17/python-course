# Module 39 Capstone: Build a Pip-Installable CLI Package

## Goal

Build a `pip`-installable command-line tool from scratch. By the end, you will have a source tree that produces a wheel via `python -m build`, installs cleanly into a fresh virtual environment with `pip install <wheel>`, and exposes a working shell command `example` that prints a greeting plus the package's own version (read from `importlib.metadata`, not hard-coded). The goal is to feel, end-to-end, how the modern packaging stack works — `pyproject.toml` to `dist/*.whl` to a command on your `PATH`.

## Why it matters

Most Python developers have never actually produced a wheel and installed it. They've written `requirements.txt`s, edited `pyproject.toml`s, maybe hacked on a `setup.py` once. But the full path — source tree → build backend → wheel → install → shim in `bin/` → CLI on `PATH` — is something you only understand by doing it once. After this exercise, when someone hands you a Python project to package and publish, every step will be familiar. You will also have a minimum-viable template you can copy into new projects.

## Starter layout

The starter is deliberately sparse:

```
39-packaging/
├── README.md
├── verify.py                # DO NOT EDIT — the autograder
├── src/
│   └── example_pkg/         # empty directory (you will add files here)
└── tests/                   # empty directory (you will add tests here)
```

You need to add:

```
39-packaging/
├── pyproject.toml           # you create this
├── src/
│   └── example_pkg/
│       ├── __init__.py      # you create this
│       └── cli.py           # you create this
└── tests/
    └── test_cli.py          # you create this
```

## Required files

### `pyproject.toml`

- `[build-system]` using **`hatchling`** as the build backend (`requires = ["hatchling"]`, `build-backend = "hatchling.build"`).
- `[project]` with:
  - `name = "example-pkg-courseXX"` — use this literal name, hyphens and all.
  - `version = "0.1.0"`.
  - `requires-python = ">=3.10"`.
  - (Optional but recommended) `description`, `readme`, `authors`.
- `[project.optional-dependencies]` with a `dev` group containing `["pytest"]`.
- `[project.scripts]` declaring `example = "example_pkg.cli:main"`.
- Any `hatchling`-specific config needed for the `src/`-layout to be picked up. (With `hatchling` + `src/example_pkg/` this usually works out of the box; if the build can't find your package, add a `[tool.hatch.build.targets.wheel] packages = ["src/example_pkg"]` stanza.)

### `src/example_pkg/__init__.py`

Can be empty, or can re-export from `cli`. Keep it simple.

### `src/example_pkg/cli.py`

A top-level `main()` function that:

1. Uses `importlib.metadata.version("example-pkg-courseXX")` to read the installed version. Do **not** hard-code the version string.
2. Prints exactly one line matching the format `hello from example-pkg <VERSION>`, where `<VERSION>` is the value from step 1. For version `0.1.0` this means the output must be `hello from example-pkg 0.1.0`.
3. Returns `0` (or returns `None` — either is acceptable as a success exit code).

`main` should be callable with no arguments.

### `tests/test_cli.py`

At least three `test_*` functions that exercise `main`. Suggested coverage:

1. `main()` runs without raising and returns `0` (or `None`).
2. The printed output contains the substring `"hello from example-pkg"`.
3. The printed output contains the package's version (fetched via `importlib.metadata.version` so the test doesn't duplicate the version string either).

Use `capsys` or `contextlib.redirect_stdout` to capture stdout in tests.

## Rules

- Python 3.12+.
- Standard library only for runtime code. `pytest` is allowed as a dev dependency (it's what you're being asked to declare).
- All tests in `verify.py` must pass.
- **Do not modify `verify.py`.** It is the autograder.

## How to run

From this capstone directory:

```
python verify.py
```

`verify.py` performs two kinds of checks:

1. **Static checks** on your source tree: parses `pyproject.toml` with `tomllib` and inspects `src/example_pkg/cli.py` with `ast.parse` to verify structure before anything is built.
2. **Build-and-install checks**: runs `python -m build` in a temp copy of your tree, confirms a `.whl` appears in `dist/`, installs that wheel into a fresh venv, runs the `example` command, captures its output, and verifies the greeting + version. The temp venv is cleaned up afterwards.

You will need `build`, `hatchling`, and `pip` available. On most systems:

```
pip install build hatchling
```

The install-and-run phase is slow (a few seconds per run) because it creates a fresh venv. Iterating on the source code alone (no build) is much faster — the static tests run in milliseconds and catch most mistakes.

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — minimal pyproject.toml</summary>

A working minimum is about fifteen lines:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "example-pkg-courseXX"
version = "0.1.0"
requires-python = ">=3.10"

[project.optional-dependencies]
dev = ["pytest"]

[project.scripts]
example = "example_pkg.cli:main"
```

The distribution name (`example-pkg-courseXX`) and the import package name (`example_pkg`) differ: hyphens aren't valid in Python identifiers, so the PyPI name uses hyphens and the importable module uses underscores. This is common — `PyYAML` distribution, `yaml` import, etc.

</details>

<details>
<summary>Hint 2 — reading your own version</summary>

```python
from importlib.metadata import version

__version__ = version("example-pkg-courseXX")
```

The argument to `version()` is the **distribution** name — the `name` field from `[project]` — not the import-package name. `importlib.metadata` reads the `METADATA` file inside the installed `example_pkg_courseXX-0.1.0.dist-info/` directory, which was written there by pip at install time and reflects whatever was in `pyproject.toml` when the wheel was built.

If this raises `PackageNotFoundError`, it means the package isn't actually installed. For the autograder, it will be — but for your own local testing, remember to `pip install -e .` first.

</details>

<details>
<summary>Hint 3 — the src/ layout</summary>

There are two common source layouts:

```
# flat layout
mypkg/                     pyproject.toml
    __init__.py            mypkg/
    cli.py                     __init__.py
                               cli.py
```

```
# src layout
pyproject.toml
src/
    mypkg/
        __init__.py
        cli.py
```

The capstone uses the `src/` layout (under `src/example_pkg/`). The advantage: the only way to run `import example_pkg` during testing is to have installed the package, because `src/` isn't on `sys.path` automatically. This catches "oh, it only works from the source directory" bugs early. `hatchling` finds the `src/example_pkg/` package by default, though depending on version you may need a `[tool.hatch.build.targets.wheel] packages = ["src/example_pkg"]` stanza in your `pyproject.toml`.

</details>

<details>
<summary>Hint 4 — testing main()</summary>

Capturing stdout in a test is easy:

```python
import contextlib
import io

def test_hello_greeting():
    from example_pkg.cli import main
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        main()
    assert "hello from example-pkg" in buf.getvalue()
```

If you're using pytest, `capsys` is cleaner:

```python
def test_hello_greeting(capsys):
    from example_pkg.cli import main
    main()
    captured = capsys.readouterr()
    assert "hello from example-pkg" in captured.out
```

Either approach is fine — `verify.py` does not inspect how you write the tests, only that they exist and pass. Its own checks use `subprocess.run(["example"], ...)` against the installed CLI.

</details>

## Reference

See the lecture for concept refreshers: `../../content/modules/39-packaging/`
