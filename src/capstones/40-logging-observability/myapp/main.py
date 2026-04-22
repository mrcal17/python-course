"""
myapp.main — the entry point that drives `mylib.process` over some inputs.

TASK: implement `run(items, log_path)`:

  - Call `myapp.configure_logging(log_path)`.
  - For each item in `items`, call `mylib.process(item)` and collect the return
    value.
  - Return the list of results.

The default item list (used when `items` is None) should include at least one
good string, one empty string, and one None, so the app produces records at
all three severities (INFO, WARNING, ERROR).
"""

from __future__ import annotations

# TODO: imports — `mylib` and `myapp` (for configure_logging).


DEFAULT_ITEMS = ["alpha", "beta-gamma", "", None, "delta"]


def run(items: list | None = None, log_path: str = "app.log") -> list:
    """Configure logging, process each item via mylib, return the results."""
    # TODO: configure logging, iterate, collect, return.
    raise NotImplementedError


if __name__ == "__main__":
    run()
