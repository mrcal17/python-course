from __future__ import annotations

import pytest

from starter import MiniArgs


# ---------- Construction ----------

def test_construct_with_prog_name():
    parser = MiniArgs(prog="tool")
    assert parser.prog == "tool"


# ---------- Flags: basic ----------

def test_long_flag_absent_is_false():
    parser = MiniArgs(prog="t")
    parser.add_flag("--verbose", "-v")
    args = parser.parse([])
    assert args.verbose is False


def test_long_flag_present_is_true():
    parser = MiniArgs(prog="t")
    parser.add_flag("--verbose", "-v")
    args = parser.parse(["--verbose"])
    assert args.verbose is True


def test_short_flag_present_is_true():
    parser = MiniArgs(prog="t")
    parser.add_flag("--verbose", "-v")
    args = parser.parse(["-v"])
    assert args.verbose is True


def test_flag_with_dash_in_name_maps_to_underscore_attr():
    parser = MiniArgs(prog="t")
    parser.add_flag("--dry-run")
    args = parser.parse(["--dry-run"])
    assert args.dry_run is True


def test_multiple_flags_independent():
    parser = MiniArgs(prog="t")
    parser.add_flag("--verbose", "-v")
    parser.add_flag("--quiet", "-q")
    args = parser.parse(["-v"])
    assert args.verbose is True
    assert args.quiet is False


# ---------- Flags: short combining ----------

def test_short_flags_combined():
    parser = MiniArgs(prog="t")
    parser.add_flag("--alpha", "-a")
    parser.add_flag("--beta", "-b")
    parser.add_flag("--gamma", "-c")
    args = parser.parse(["-abc"])
    assert args.alpha is True
    assert args.beta is True
    assert args.gamma is True


# ---------- Options: basic ----------

def test_option_default_when_absent():
    parser = MiniArgs(prog="t")
    parser.add_option("--count", "-c", type=int, default=1)
    args = parser.parse([])
    assert args.count == 1


def test_option_long_space_value():
    parser = MiniArgs(prog="t")
    parser.add_option("--count", "-c", type=int, default=1)
    args = parser.parse(["--count", "7"])
    assert args.count == 7


def test_option_long_equals_value():
    parser = MiniArgs(prog="t")
    parser.add_option("--count", "-c", type=int, default=1)
    args = parser.parse(["--count=42"])
    assert args.count == 42


def test_option_short_space_value():
    parser = MiniArgs(prog="t")
    parser.add_option("--count", "-c", type=int, default=1)
    args = parser.parse(["-c", "9"])
    assert args.count == 9


def test_option_type_float():
    parser = MiniArgs(prog="t")
    parser.add_option("--ratio", type=float, default=0.0)
    args = parser.parse(["--ratio", "3.14"])
    assert args.ratio == 3.14


def test_option_type_str_default():
    parser = MiniArgs(prog="t")
    parser.add_option("--name", default="anon")
    args = parser.parse(["--name", "ada"])
    assert args.name == "ada"


def test_option_default_none_when_no_default_given():
    parser = MiniArgs(prog="t")
    parser.add_option("--name")
    args = parser.parse([])
    assert args.name is None


# ---------- Positional ----------

def test_single_positional():
    parser = MiniArgs(prog="t")
    parser.add_positional("input")
    args = parser.parse(["file.txt"])
    assert args.input == "file.txt"


def test_multiple_positionals_in_order():
    parser = MiniArgs(prog="t")
    parser.add_positional("src")
    parser.add_positional("dst")
    args = parser.parse(["a.txt", "b.txt"])
    assert args.src == "a.txt"
    assert args.dst == "b.txt"


def test_positional_with_type_converter():
    parser = MiniArgs(prog="t")
    parser.add_positional("n", type=int)
    args = parser.parse(["42"])
    assert args.n == 42


# ---------- Mixed ----------

def test_flag_then_positional():
    parser = MiniArgs(prog="t")
    parser.add_flag("--verbose", "-v")
    parser.add_positional("input")
    args = parser.parse(["--verbose", "file.txt"])
    assert args.verbose is True
    assert args.input == "file.txt"


def test_option_then_positional():
    parser = MiniArgs(prog="t")
    parser.add_option("--count", "-c", type=int, default=1)
    parser.add_positional("input")
    args = parser.parse(["-c", "3", "file.txt"])
    assert args.count == 3
    assert args.input == "file.txt"


def test_positional_then_flag():
    parser = MiniArgs(prog="t")
    parser.add_flag("--verbose", "-v")
    parser.add_positional("input")
    args = parser.parse(["file.txt", "-v"])
    assert args.input == "file.txt"
    assert args.verbose is True


def test_everything_together():
    parser = MiniArgs(prog="t")
    parser.add_flag("--verbose", "-v")
    parser.add_flag("--quiet", "-q")
    parser.add_option("--count", "-c", type=int, default=1)
    parser.add_positional("input")
    args = parser.parse(["-v", "--count=5", "data.csv"])
    assert args.verbose is True
    assert args.quiet is False
    assert args.count == 5
    assert args.input == "data.csv"


# ---------- Errors ----------

def test_unknown_long_flag_raises():
    parser = MiniArgs(prog="t")
    parser.add_flag("--verbose", "-v")
    with pytest.raises(Exception) as excinfo:
        parser.parse(["--nope"])
    assert "--nope" in str(excinfo.value) or "nope" in str(excinfo.value)


def test_unknown_short_flag_raises():
    parser = MiniArgs(prog="t")
    parser.add_flag("--verbose", "-v")
    with pytest.raises(Exception) as excinfo:
        parser.parse(["-x"])
    assert "x" in str(excinfo.value)


def test_missing_required_positional_raises():
    parser = MiniArgs(prog="t")
    parser.add_positional("input")
    with pytest.raises(Exception) as excinfo:
        parser.parse([])
    assert "input" in str(excinfo.value)


def test_missing_value_for_option_raises():
    parser = MiniArgs(prog="t")
    parser.add_option("--count", "-c", type=int, default=1)
    with pytest.raises(Exception) as excinfo:
        parser.parse(["--count"])
    assert "count" in str(excinfo.value).lower()


def test_too_many_positionals_raises():
    parser = MiniArgs(prog="t")
    parser.add_positional("input")
    with pytest.raises(Exception):
        parser.parse(["a", "b"])


# ---------- Help ----------

def test_help_long_exits_zero(capsys):
    parser = MiniArgs(prog="tool")
    parser.add_flag("--verbose", "-v")
    with pytest.raises(SystemExit) as excinfo:
        parser.parse(["--help"])
    assert excinfo.value.code == 0


def test_help_short_exits_zero(capsys):
    parser = MiniArgs(prog="tool")
    parser.add_flag("--verbose", "-v")
    with pytest.raises(SystemExit) as excinfo:
        parser.parse(["-h"])
    assert excinfo.value.code == 0


def test_help_output_contains_prog_name(capsys):
    parser = MiniArgs(prog="mytool")
    parser.add_flag("--verbose", "-v")
    with pytest.raises(SystemExit):
        parser.parse(["--help"])
    captured = capsys.readouterr()
    assert "mytool" in captured.out


def test_help_output_lists_registered_flags_and_positionals(capsys):
    parser = MiniArgs(prog="tool")
    parser.add_flag("--verbose", "-v")
    parser.add_option("--count", "-c", type=int, default=1)
    parser.add_positional("input")
    with pytest.raises(SystemExit):
        parser.parse(["--help"])
    captured = capsys.readouterr()
    out = captured.out
    assert "verbose" in out
    assert "count" in out
    assert "input" in out
