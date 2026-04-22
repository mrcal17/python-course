from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Callable


class MiniArgs:
    def __init__(self, prog: str) -> None:
        self.prog: str = prog
        # Suggested storage:
        # - self._flags: list of registered flag records
        # - self._options: list of registered option records
        # - self._positionals: list of registered positional records
        # - self._by_name: dict mapping every registered name ("--verbose", "-v", ...)
        #   to its record, for fast lookup during parse()
        # You can pick any representation you like as long as the public API works.
        raise NotImplementedError

    def add_flag(self, *names: str) -> None:
        """Register a boolean flag. Default is False; presence sets to True.

        At least one long form (starting with '--') is expected.
        """
        raise NotImplementedError

    def add_option(self, *names: str, type: Callable[[str], Any] = str, default: Any = None) -> None:
        """Register an optional argument that takes a value.

        `type` is a one-argument converter applied to the raw string.
        `default` is used when the option is not present in argv.
        """
        raise NotImplementedError

    def add_positional(self, name: str, *, type: Callable[[str], Any] = str) -> None:
        """Register a required positional argument by destination name."""
        raise NotImplementedError

    def parse(self, argv: list[str]) -> SimpleNamespace:
        """Parse argv and return a namespace with one attribute per registered argument.

        Must handle:
          - long flags:       --verbose
          - short flags:      -v
          - short-flag combining: -abc  ==  -a -b -c
          - --flag=value      and    --flag value
          - -c 3
          - positional arguments in declaration order
          - --help / -h: print usage to stdout, raise SystemExit(0)
          - unknown flag: raise (an appropriate error type) with the flag name in the message
          - missing required positional: raise with the missing name
          - missing value for an option: raise with the option name
        """
        raise NotImplementedError

    def format_usage(self) -> str:
        """Return the help / usage string. Must include self.prog, all flags, options, and positionals."""
        raise NotImplementedError
