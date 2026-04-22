"""
Tests for Module 40 capstone: mylib + myapp logging setup.

We use plain `def test_*` + `assert`. No pytest fixtures required.

Because `logging` has a single global tree, each test that touches logging
state first snapshots + clears + restores via the helpers below.
"""

from __future__ import annotations

import io
import json
import logging
import logging.config
import os
import sys
import tempfile


# ---------- helpers ----------

def _snapshot_logging_state():
    """Capture enough state to restore after a test mutates global logging."""
    root = logging.getLogger()
    state = {
        "root_handlers": list(root.handlers),
        "root_level": root.level,
        "loggerDict": dict(logging.Logger.manager.loggerDict),
        "per_logger": {
            name: (lg.level, list(lg.handlers), lg.propagate)
            for name, lg in logging.Logger.manager.loggerDict.items()
            if isinstance(lg, logging.Logger)
        },
    }
    return state


def _restore_logging_state(state):
    root = logging.getLogger()
    root.handlers = state["root_handlers"]
    root.level = state["root_level"]
    for name, (level, handlers, propagate) in state["per_logger"].items():
        lg = logging.Logger.manager.loggerDict.get(name)
        if isinstance(lg, logging.Logger):
            lg.level = level
            lg.handlers = handlers
            lg.propagate = propagate


def _clear_logging_state():
    """Reset the logging tree to a known-empty shape for a test."""
    root = logging.getLogger()
    root.handlers.clear()
    root.level = logging.WARNING
    for name, lg in list(logging.Logger.manager.loggerDict.items()):
        if isinstance(lg, logging.Logger):
            lg.handlers.clear()
            lg.level = logging.NOTSET
            lg.propagate = True


class CollectHandler(logging.Handler):
    """Capture records for inspection in tests."""
    def __init__(self, level=logging.NOTSET):
        super().__init__(level)
        self.records: list[logging.LogRecord] = []

    def emit(self, record):
        self.records.append(record)


def _tmp_log_path():
    fd, path = tempfile.mkstemp(prefix="cap40_", suffix=".log")
    os.close(fd)
    return path


# Ensure the capstone's packages are importable from the tests directory.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# ==================================================================
# Group 1: mylib behaves like a library (no root configuration).
# ==================================================================

def test_mylib_importable():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        import mylib  # noqa: F401
        assert hasattr(mylib, "process")
    finally:
        _restore_logging_state(snap)


def test_mylib_does_not_add_handlers_to_root_on_import():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        # Remove cached module so reimport runs __init__ again.
        for mod in list(sys.modules):
            if mod == "mylib" or mod.startswith("mylib."):
                del sys.modules[mod]
        import mylib  # noqa: F401
        assert logging.getLogger().handlers == [], (
            f"library import leaked handlers onto the root: "
            f"{logging.getLogger().handlers!r}"
        )
    finally:
        _restore_logging_state(snap)


def test_mylib_does_not_change_root_level_on_import():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    # Baseline: root's level is WARNING after a clear
    assert logging.getLogger().level == logging.WARNING
    try:
        for mod in list(sys.modules):
            if mod == "mylib" or mod.startswith("mylib."):
                del sys.modules[mod]
        import mylib  # noqa: F401
        assert logging.getLogger().level == logging.WARNING
    finally:
        _restore_logging_state(snap)


def test_mylib_package_logger_has_null_handler():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        for mod in list(sys.modules):
            if mod == "mylib" or mod.startswith("mylib."):
                del sys.modules[mod]
        import mylib  # noqa: F401
        lg = logging.getLogger("mylib")
        assert any(isinstance(h, logging.NullHandler) for h in lg.handlers), (
            f"mylib package logger should have a NullHandler; got {lg.handlers!r}"
        )
    finally:
        _restore_logging_state(snap)


def test_mylib_core_logger_uses_dunder_name():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        from mylib import core
        assert core.log.name == core.__name__, (
            f"mylib.core logger name should be __name__ "
            f"({core.__name__}); got {core.log.name!r}"
        )
        assert core.log.name.startswith("mylib"), (
            f"logger name should live under the mylib tree; got {core.log.name!r}"
        )
    finally:
        _restore_logging_state(snap)


# ==================================================================
# Group 2: mylib.process return values and emitted records.
# ==================================================================

def test_process_returns_length_for_string():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        from mylib import process
        assert process("hello") == 5
    finally:
        _restore_logging_state(snap)


def test_process_returns_length_for_list():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        from mylib import process
        assert process(["a", "b", "c"]) == 3
    finally:
        _restore_logging_state(snap)


def test_process_empty_string_returns_zero_sentinel():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        from mylib import process
        assert process("") == 0
    finally:
        _restore_logging_state(snap)


def test_process_none_returns_error_sentinel():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        from mylib import process
        assert process(None) == -1
    finally:
        _restore_logging_state(snap)


def test_process_emits_info_on_good_input():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        # Attach a capture handler on the root; records propagate up.
        ch = CollectHandler()
        root = logging.getLogger()
        root.setLevel(logging.DEBUG)
        root.addHandler(ch)

        from mylib import process
        process("hello")

        levels = [r.levelname for r in ch.records]
        assert "INFO" in levels, f"expected INFO record, got levels {levels!r}"
    finally:
        _restore_logging_state(snap)


def test_process_emits_warning_on_empty_input():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        ch = CollectHandler()
        root = logging.getLogger()
        root.setLevel(logging.DEBUG)
        root.addHandler(ch)

        from mylib import process
        process("")

        levels = [r.levelname for r in ch.records]
        assert "WARNING" in levels, f"expected WARNING record, got levels {levels!r}"
    finally:
        _restore_logging_state(snap)


def test_process_emits_error_on_none():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        ch = CollectHandler()
        root = logging.getLogger()
        root.setLevel(logging.DEBUG)
        root.addHandler(ch)

        from mylib import process
        process(None)

        levels = [r.levelname for r in ch.records]
        assert "ERROR" in levels, f"expected ERROR record, got levels {levels!r}"
    finally:
        _restore_logging_state(snap)


def test_process_records_come_from_mylib_logger():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        ch = CollectHandler()
        root = logging.getLogger()
        root.setLevel(logging.DEBUG)
        root.addHandler(ch)

        from mylib import process
        process("hello")

        assert ch.records, "no records captured"
        names = {r.name for r in ch.records}
        assert any(n.startswith("mylib") for n in names), (
            f"records should come from a logger under the mylib tree; got {names!r}"
        )
    finally:
        _restore_logging_state(snap)


def test_process_info_message_includes_item_text():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        ch = CollectHandler()
        root = logging.getLogger()
        root.setLevel(logging.DEBUG)
        root.addHandler(ch)

        from mylib import process
        process("payload-xyz")

        info_msgs = [r.getMessage() for r in ch.records if r.levelname == "INFO"]
        assert any("payload-xyz" in m for m in info_msgs), (
            f"INFO record should mention the item; got messages {info_msgs!r}"
        )
    finally:
        _restore_logging_state(snap)


# ==================================================================
# Group 3: JsonFormatter produces valid JSON with the required fields.
# ==================================================================

def test_json_formatter_returns_valid_json():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        from myapp.formatters import JsonFormatter
        fmt = JsonFormatter()
        rec = logging.LogRecord(
            name="x.y", level=logging.INFO, pathname=__file__, lineno=1,
            msg="hello %s", args=("world",), exc_info=None,
        )
        out = fmt.format(rec)
        parsed = json.loads(out)  # must be valid JSON
        assert isinstance(parsed, dict)
    finally:
        _restore_logging_state(snap)


def test_json_formatter_includes_level_field():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        from myapp.formatters import JsonFormatter
        fmt = JsonFormatter()
        rec = logging.LogRecord(
            name="x", level=logging.WARNING, pathname=__file__, lineno=1,
            msg="heads up", args=(), exc_info=None,
        )
        parsed = json.loads(fmt.format(rec))
        assert parsed["level"] == "WARNING"
    finally:
        _restore_logging_state(snap)


def test_json_formatter_includes_logger_name_field():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        from myapp.formatters import JsonFormatter
        fmt = JsonFormatter()
        rec = logging.LogRecord(
            name="mylib.core", level=logging.ERROR, pathname=__file__, lineno=1,
            msg="bad", args=(), exc_info=None,
        )
        parsed = json.loads(fmt.format(rec))
        assert parsed["logger"] == "mylib.core"
    finally:
        _restore_logging_state(snap)


def test_json_formatter_includes_rendered_message():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    try:
        from myapp.formatters import JsonFormatter
        fmt = JsonFormatter()
        rec = logging.LogRecord(
            name="x", level=logging.INFO, pathname=__file__, lineno=1,
            msg="hello %s", args=("world",), exc_info=None,
        )
        parsed = json.loads(fmt.format(rec))
        assert parsed["message"] == "hello world"
    finally:
        _restore_logging_state(snap)


# ==================================================================
# Group 4: myapp.configure_logging installs the right shape.
# ==================================================================

def test_configure_logging_installs_two_handlers_on_root():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        import myapp
        myapp.configure_logging(log_path)

        root = logging.getLogger()
        assert len(root.handlers) == 2, (
            f"expected 2 handlers on root; got {len(root.handlers)}: "
            f"{root.handlers!r}"
        )
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


def test_configure_logging_root_level_is_debug():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        import myapp
        myapp.configure_logging(log_path)
        assert logging.getLogger().level == logging.DEBUG
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


def test_configure_logging_console_handler_at_info():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        import myapp
        myapp.configure_logging(log_path)

        root = logging.getLogger()
        # Find StreamHandler that is not a FileHandler.
        console = [
            h for h in root.handlers
            if isinstance(h, logging.StreamHandler)
            and not isinstance(h, logging.FileHandler)
        ]
        assert len(console) == 1, f"expected one console StreamHandler; got {console!r}"
        assert console[0].level == logging.INFO, (
            f"console handler should be INFO; got {console[0].level}"
        )
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


def test_configure_logging_file_handler_at_warning():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        import myapp
        myapp.configure_logging(log_path)

        root = logging.getLogger()
        file_h = [h for h in root.handlers if isinstance(h, logging.FileHandler)]
        assert len(file_h) == 1, f"expected one FileHandler; got {file_h!r}"
        assert file_h[0].level == logging.WARNING, (
            f"file handler should be WARNING; got {file_h[0].level}"
        )
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


# ==================================================================
# Group 5: end-to-end routing through myapp.main.run.
# ==================================================================

def test_run_writes_file_with_warning_and_error_only():
    """File handler at WARNING+ should NOT contain any INFO lines."""
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        from myapp.main import run
        run(items=["good", "", None, "ok"], log_path=log_path)

        # Close handlers so the file is flushed/released.
        for h in list(logging.getLogger().handlers):
            h.close()
            logging.getLogger().removeHandler(h)

        with open(log_path, "r") as f:
            lines = [ln for ln in f.read().splitlines() if ln.strip()]

        assert lines, "file log should contain at least one line"
        for ln in lines:
            parsed = json.loads(ln)  # each line valid JSON
            assert parsed["level"] in ("WARNING", "ERROR", "CRITICAL"), (
                f"file handler (WARNING+) leaked a lower-level line: {parsed!r}"
            )
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


def test_run_file_contains_both_warning_and_error():
    """With one empty + one None input, expect both WARNING and ERROR in file."""
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        from myapp.main import run
        run(items=["ok", "", None], log_path=log_path)

        for h in list(logging.getLogger().handlers):
            h.close()
            logging.getLogger().removeHandler(h)

        with open(log_path, "r") as f:
            levels = [json.loads(ln)["level"] for ln in f.read().splitlines() if ln.strip()]

        assert "WARNING" in levels, f"expected WARNING in file; got {levels!r}"
        assert "ERROR" in levels, f"expected ERROR in file; got {levels!r}"
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


def test_run_console_sees_info_lines():
    """Console handler at INFO+ should see INFO records from mylib."""
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        from myapp.main import run
        # Run to install handlers.
        run(items=["x"], log_path=log_path)

        # Find the console StreamHandler and capture its stream going forward.
        root = logging.getLogger()
        console = [
            h for h in root.handlers
            if isinstance(h, logging.StreamHandler)
            and not isinstance(h, logging.FileHandler)
        ][0]
        buf = io.StringIO()
        console.stream = buf

        # Emit through a mylib logger via propagation.
        from mylib import process
        process("visible-on-console")

        output = buf.getvalue()
        assert "visible-on-console" in output, (
            f"console should have seen the INFO record; got {output!r}"
        )
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


def test_run_returns_results_list():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        from myapp.main import run
        results = run(items=["abc", "", None, "wxyz"], log_path=log_path)
        assert results == [3, 0, -1, 4], f"got {results!r}"
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


def test_run_with_default_items_runs_and_produces_file():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        from myapp.main import run
        run(log_path=log_path)  # uses DEFAULT_ITEMS

        for h in list(logging.getLogger().handlers):
            h.close()
            logging.getLogger().removeHandler(h)

        with open(log_path, "r") as f:
            text = f.read()
        assert text.strip(), "default-items run should produce some file output"
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


# ==================================================================
# Group 6: library records actually propagate to app-configured handlers.
# ==================================================================

def test_mylib_records_reach_app_console_handler():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        import myapp
        myapp.configure_logging(log_path)

        # Replace the console stream with a buffer.
        root = logging.getLogger()
        console = [
            h for h in root.handlers
            if isinstance(h, logging.StreamHandler)
            and not isinstance(h, logging.FileHandler)
        ][0]
        buf = io.StringIO()
        console.stream = buf

        from mylib import process
        process("propagated")

        out = buf.getvalue()
        assert "propagated" in out, (
            f"mylib INFO record should propagate to the app's console handler; "
            f"got {out!r}"
        )
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


def test_mylib_records_reach_app_file_handler():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        import myapp
        myapp.configure_logging(log_path)

        from mylib import process
        process(None)  # -> ERROR

        for h in list(logging.getLogger().handlers):
            h.close()
            logging.getLogger().removeHandler(h)

        with open(log_path, "r") as f:
            lines = [json.loads(ln) for ln in f.read().splitlines() if ln.strip()]

        loggers = {entry["logger"] for entry in lines}
        assert any(n.startswith("mylib") for n in loggers), (
            f"file should contain a record from a mylib logger; got loggers {loggers!r}"
        )
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass


def test_file_lines_are_each_valid_json():
    snap = _snapshot_logging_state()
    _clear_logging_state()
    log_path = _tmp_log_path()
    try:
        from myapp.main import run
        run(items=["a", "", None, "bcd"], log_path=log_path)

        for h in list(logging.getLogger().handlers):
            h.close()
            logging.getLogger().removeHandler(h)

        with open(log_path, "r") as f:
            for ln in f.read().splitlines():
                if not ln.strip():
                    continue
                # Must be valid JSON — this raises otherwise.
                json.loads(ln)
    finally:
        _restore_logging_state(snap)
        try: os.unlink(log_path)
        except OSError: pass
