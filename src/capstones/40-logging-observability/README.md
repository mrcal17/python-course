# Module 40 Capstone: `mylib` + `myapp`

## Goal

Build a small library/application pair that correctly observes the single most important rule in Python logging: **libraries emit records, applications configure handlers.** `mylib` exposes one function, `mylib.process`, that emits `INFO`, `WARNING`, and `ERROR` records at appropriate points. `myapp` imports `mylib`, configures logging once via `dictConfig` with two handlers (a plain-text console handler at `INFO+` and a JSON file handler at `WARNING+`), and calls `mylib.process` across a small dataset. By the end, a single call to `myapp.main.run()` should produce:

- INFO and WARNING lines on the console (plain text).
- WARNING and ERROR lines in a log file (JSON, one object per line).
- No duplication, no missing records, no configuration leaking out of `myapp`.

## Why it matters

The library/application split is the one logging convention that, once you internalize it, never bites you again. Libraries that configure logging are libraries other people fight. Libraries that emit records and attach a `NullHandler` at package level slot cleanly into any application's logging setup — the application controls routing, the library controls content, and propagation does the gluing. This capstone also gives you a reference `dictConfig` you can crib from forever: two handlers, two formatters, per-handler level filtering, plain text for humans and JSON for machines.

## Required components

### `mylib/__init__.py`

- Attach a `NullHandler` to `mylib`'s package-level logger.
- Expose the `process` function (re-export from `mylib.core`, or define it here — your call).
- **Must not** call `basicConfig`, add handlers to the root, or set levels on any logger outside the `mylib` tree.

### `mylib/core.py` (or wherever `process` lives)

- Get a logger via `logging.getLogger(__name__)`.
- `process(item)`:
  - Emit `INFO` at entry, including the item in the message.
  - If `item` is an empty string or empty iterable, emit `WARNING` and return a sentinel (e.g. `0`).
  - If `item` is `None`, emit `ERROR` and return a sentinel (e.g. `-1`).
  - Otherwise return `len(item)`.

### `myapp/__init__.py`

- Provide a `configure_logging()` function (or call `dictConfig` at import time — either is acceptable, but `configure_logging()` is more testable).
- The configuration must produce:
  - **Console handler:** `logging.StreamHandler`, level `INFO`, plain-text formatter including level, logger name, and message.
  - **File handler:** `logging.FileHandler` (or the provided JSON-writing handler/formatter), level `WARNING`, writing valid JSON objects one per line to a file path you choose (parametrize via arg or env var).
  - **Root logger** at `DEBUG` with both handlers attached.
- Use a module-level logger via `logging.getLogger(__name__)`.

### `myapp/main.py`

- Imports `mylib` and calls `mylib.process(...)` across a small list of inputs including at least one good string, one empty string, and `None`.
- Exposes a `run(items=None, log_path=...)` function so tests can drive it.

## Rules

- Python 3.12+.
- Standard library only (`logging`, `logging.config`, `logging.handlers`, `json`, etc.). No third-party packages.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — what goes in `mylib/__init__.py`</summary>

Exactly two things you care about:

```python
import logging
logging.getLogger(__name__).addHandler(logging.NullHandler())
```

Plus re-exports of whatever `process` is. That's it. No `basicConfig`, no handlers on the root, no levels. Keep this file boring on purpose.

</details>

<details>
<summary>Hint 2 — the shape of `dictConfig`</summary>

A `dictConfig` is always the same skeleton. Fill in each section:

```python
{
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": { ... },
    "handlers": { ... },
    "root": {
        "level": "DEBUG",
        "handlers": [ ... ],
    },
}
```

The `"()"` key inside a formatter is the "factory" form — set it to a dotted path of a callable (like `myapp.formatters.JsonFormatter`) and `dictConfig` constructs it for you. The other keys in the dict are passed as kwargs.

</details>

<details>
<summary>Hint 3 — a minimal JSON formatter</summary>

Subclass `logging.Formatter` and override `format`. The record has attributes you want (`levelname`, `name`, `getMessage()`, `created` or `asctime`). Build a dict, `json.dumps` it, return the string. That is the whole thing.

Your formatter does not need to handle `extra=` for this capstone unless the tests demand it; check what the tests actually assert about the JSON shape.

</details>

<details>
<summary>Hint 4 — testing log output without launching a process</summary>

The stdlib has everything you need:

- `logging.handlers` has handlers that capture to memory.
- You can attach a `StreamHandler` with a `io.StringIO` stream and read the buffer back.
- For structured output, read the file (it's just text) and `json.loads` each line.
- `pytest`'s `caplog` fixture is also useful, but this capstone's tests use plain `def test_*` — the student uses `StringIO` or a custom handler subclass for assertions.

</details>

<details>
<summary>Hint 5 — "my library configured the root, and now my test fails"</summary>

If `test_mylib_does_not_configure_root` fails, trace every module-level line of `mylib` and its submodules. Any one of these is the culprit:

- `logging.basicConfig(...)` at module level or inside a helper you call at import.
- `logging.getLogger().addHandler(...)` — `getLogger()` with no argument is the root.
- `logging.getLogger("mylib").setLevel(...)` is technically allowed (it's your own logger), but setting levels on anything else is not.

The `NullHandler` attached to the `mylib` tree is fine — it's on `mylib`, not the root.

</details>

## Reference

See the module lecture for concept refreshers: `../../content/modules/40-logging-observability/`
