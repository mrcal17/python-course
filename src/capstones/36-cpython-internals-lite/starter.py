from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Program:
    """A compiled 'code object' for the StackMachine.

    instructions: list of (opcode_name, *args) tuples.
    consts:       list of constant values referenced by LOAD_CONST.
    num_locals:   number of local variable slots available in a run.
    """

    instructions: list[tuple[Any, ...]]
    consts: list[Any] = field(default_factory=list)
    num_locals: int = 0


def run(program: Program, args: list[Any] | None = None, trace: bool = False) -> Any:
    """Execute `program` with initial local slots seeded from `args`.

    Returns the value RETURN-ed by the program, or None if execution
    falls off the end without a RETURN.

    When trace=True, each executed instruction prints one line in the format:
        ip=<int> <OPCODE> <args_tuple>  stack=<stack repr>
    """
    raise NotImplementedError


# --- A sample factorial program you can run manually ---
# Not used by the tests directly; the tests build their own programs.
# Provided so you can experiment with `run(factorial_program(), [5])`.

def factorial_program() -> Program:
    """Build a Program that computes factorial(n) where n is in local slot 0."""
    raise NotImplementedError
