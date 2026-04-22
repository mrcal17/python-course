# Module 6 Capstone: `MiniArgs`

## Goal

Build a small command-line argument parser — a toy `argparse` — that exercises everything this module covered: `*args`/`**kwargs` pass-through, keyword-only configuration, sensible defaults without the mutable-default trap, function-as-object storage for type converters, and a `parse()` method that builds a namespace-style result object. By the end, you'll have a working parser that handles long flags, short flags, short-flag combining, `--flag=value` syntax, positional arguments, and `--help`.

## Why it matters

Every non-trivial Python CLI goes through a parser — `argparse`, `click`, `typer`, `fire`, or one you've written yourself. They all look roughly the way `MiniArgs` looks: an object you register arguments on, a `parse` method that walks a list of strings, a namespace-like result. Writing one yourself makes the real ones legible afterward: you'll recognize the `store_true` flag shape, the `type=` converter, the difference between optional and positional arguments, and the usage-string format. This is also a natural place to *use* `*args, **kwargs`, keyword-only parameters, default arguments, and functions stored in attributes — every technique from the module shows up.

## The API

```python
parser = MiniArgs(prog="tool")
parser.add_flag("--verbose", "-v")
parser.add_option("--count", "-c", type=int, default=1)
parser.add_positional("input", type=str)

args = parser.parse(["--verbose", "-c", "3", "file.txt"])
# args.verbose  -> True
# args.count    -> 3
# args.input    -> "file.txt"
```

### `MiniArgs(prog: str)`

Construct a parser. `prog` is the program name used in the `--help` output.

### `add_flag(*names)`

Register a boolean flag. Accepts one or more name strings, each starting with `-`. At least one long form (e.g. `--verbose`) is expected; short forms (e.g. `-v`) are optional but common. The destination attribute name is derived from the first long name (strip leading `--`, replace `-` with `_`).

Default value is `False`; presence of the flag sets it to `True`.

### `add_option(*names, type=str, default=None)`

Register an optional argument that takes a value. `type` is a callable applied to the raw string (e.g. `int`, `float`, `pathlib.Path`) — functions-as-objects at work. `default` is the value used if the option isn't provided. `type` and `default` must be keyword-only.

### `add_positional(name, *, type=str)`

Register a required positional argument by name. `type` must be keyword-only. Positional arguments are filled in the order they're registered, after all optional arguments in the `argv` list are consumed.

### `parse(argv: list[str]) -> Namespace`

Parse `argv`. Returns a `Namespace`-style object whose attributes are the destination names of registered arguments. A `Namespace` is any object where `ns.name` returns the parsed value — `types.SimpleNamespace` works, or a small custom class.

## Required behavior

- **Long flags:** `--verbose` sets the flag to `True`.
- **Short flags:** `-v` does the same as its registered long form.
- **Short-flag combining:** `-abc` means `-a -b -c` (only for flags with no values).
- **`--flag=value`:** `--count=3` and `--count 3` both set `count` to 3.
- **Short option values:** `-c 3` works. (`-c3` without a space is not required.)
- **Positional vs optional separation:** positional arguments fill in declaration order, from whatever remains after flags and options are consumed.
- **Errors:**
  - Unknown flag (`--nope`) raises an error including the flag name.
  - Missing required positional raises an error listing the missing argument.
  - Missing value for an option (`--count` with nothing after) raises.
- **Help:** if `--help` or `-h` is present in `argv`, `parse` prints a usage string to stdout and raises `SystemExit(0)` — matching the `argparse` convention. The usage string includes the program name and lists the registered flags, options (with their defaults), and positionals.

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
<summary>Hint 1 — how to represent a registered argument</summary>

Each `add_*` call should produce a small record you store in a list or dict. That record carries the names, the destination attribute name, the kind (flag/option/positional), the type converter, and the default. A dataclass is natural here. A dict works too.

</details>

<details>
<summary>Hint 2 — parsing the argv loop</summary>

Walk `argv` with an index you control (not a `for` loop), because options consume the *next* token too (`-c 3`). A `while i < len(argv):` with explicit `i += 1` or `i += 2` is the usual shape. For each token, decide: is it `--long`, `--long=value`, `-short`, `-shortcombined`, or positional?

</details>

<details>
<summary>Hint 3 — deriving the destination attribute name</summary>

For `--verbose`, strip two leading `-` characters and replace any internal `-` with `_`: `"--log-level"` becomes `"log_level"`. For positionals, the name *is* the destination (no transformation needed).

</details>

<details>
<summary>Hint 4 — short-flag combining</summary>

`-abc` means three separate flags `-a -b -c`. After matching the leading `-` and seeing more than one character, iterate through the characters and look each up as a registered short flag. If any of them is actually an option (takes a value), that's an error — combining is only valid for flags.

</details>

<details>
<summary>Hint 5 — help and `SystemExit`</summary>

`argparse` exits with `SystemExit(0)` after printing help. You can do the same: `print(usage); raise SystemExit(0)`. This way tests can catch `SystemExit` and inspect the exit code / the captured stdout.

</details>

<details>
<summary>Hint 6 — Namespace</summary>

`types.SimpleNamespace` exists exactly for this: `from types import SimpleNamespace; return SimpleNamespace(**values)`. The tests only use attribute access, so anything with dynamic attributes works.

</details>

## Reference

See the lecture for concept refreshers: `../lecture.mdx`
