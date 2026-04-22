# Module 36 Capstone: `StackMachine`

## Goal

Build a tiny bytecode interpreter — a stack-based virtual machine with about a dozen opcodes, a value stack, local-variable slots, and a dispatch loop. It will not run CPython bytecode; it runs its *own* bytecode that you will hand-assemble. The point is to internalize the shape of a VM: how fetch-decode-execute works, how a stack-based calling convention moves arguments and results, and how control flow is "just" integer jumps into the instruction list.

By the end, you will have written a program that executes `factorial(n)` via an explicit loop in your own bytecode, trace-prints every instruction as it runs, and reports the final result. Once you've written your own VM you stop being surprised by CPython's.

## Why it matters

A VM is the thing that turns a stream of instructions into observable behavior. CPython's `ceval.c` is a sprawling, highly optimized version of exactly what you're about to write — a `while True:` loop that reads the next opcode, dispatches on it, and manipulates a stack and locals. Every Python program you have ever run went through that loop. Writing a toy version pays off twice: you understand the loop, and you understand why `dis` output reads the way it does (every row is one trip through the loop).

The model here is deliberately CPython-shaped, just scaled way down:

- A **program** is a list of instructions plus a list of compile-time constants plus a local-variable count. This is a stripped-down analogue of a CPython "code object."
- **Running** the program creates a fresh value stack (a Python list) and a fresh locals array (a Python list of length `num_locals`).
- **Each step** pops the next instruction, matches on the opcode, and mutates the stack or the locals or the instruction pointer.
- **Tracing** is a boolean that, when on, prints a one-line record per step: the instruction pointer, the opcode, its arguments, and the stack contents after the step.

## The instruction set

Each instruction is a Python tuple whose first element is the opcode name (a string) and whose remaining elements are its arguments. You must implement exactly these opcodes:

| Opcode             | Stack effect                                           | Notes                                                                 |
|--------------------|--------------------------------------------------------|-----------------------------------------------------------------------|
| `("LOAD_CONST", i)`| push `consts[i]`                                       | `i` is an index into the program's `consts` list                      |
| `("LOAD_LOCAL", i)`| push `locals[i]`                                       | `i` is an index into the locals array                                 |
| `("STORE_LOCAL", i)`| pop top, write to `locals[i]`                         | inverse of `LOAD_LOCAL`                                               |
| `("BINARY_ADD",)`  | pop `b`, pop `a`, push `a + b`                         | left operand is deeper in the stack                                   |
| `("BINARY_SUB",)`  | pop `b`, pop `a`, push `a - b`                         |                                                                       |
| `("BINARY_MUL",)`  | pop `b`, pop `a`, push `a * b`                         |                                                                       |
| `("COMPARE_LT",)`  | pop `b`, pop `a`, push `a < b`                         | result is a Python `bool`                                             |
| `("JUMP_IF_FALSE", target)`| pop top; if falsy, set ip to `target`          | `target` is an instruction index                                      |
| `("JUMP", target)` | unconditionally set ip to `target`                     |                                                                       |
| `("CALL", n)`      | pop `n` arguments, pop a callable, push `callable(*args)`| pseudo-op: the callable can be a Python builtin like `print`         |
| `("RETURN",)`      | pop top, stop execution, return popped value           | if stack is empty, return `None`                                      |
| `("PRINT",)`       | pop top, print it                                      | simple convenience opcode                                             |

The ip ("instruction pointer") auto-advances by 1 after every step *unless* the step was a jump, in which case the opcode sets ip directly. `RETURN` terminates the main loop and returns the popped value.

## Required API

```python
Program(instructions, consts, num_locals)
    # instructions: list[tuple[str, ...]]   -- the bytecode
    # consts:       list                    -- constants referenced by LOAD_CONST
    # num_locals:   int                     -- size of the locals array

run(program, args, trace=False) -> any
    # args: list of initial values to seed locals[0:len(args)] with.
    # Returns the RETURN-ed value, or None if the program ends without RETURN.
    # When trace=True, print one line per executed instruction in the format:
    #   "ip=<ip> <OPCODE> <args>  stack=<stack after>"
```

Implement `Program` as a small dataclass or plain class — its fields need only be readable; nothing writes to them during `run`.

## Rules

- Python 3.12+.
- Standard library only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.
- The value stack is a Python list; push = `append`, pop = `pop()`.
- The locals array is a Python list of length `num_locals`, initialized to `None`, with `args` copied into slots 0, 1, 2, ... at startup.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

## A worked example: factorial

Here is a factorial-of-`n` program, expressed in your opcode set. Locals: `n` at slot 0, `result` at slot 1, `i` at slot 2.

```python
fact_program = Program(
    consts=[1, 1],  # const[0] = 1 (init for result), const[1] = 1 (step)
    num_locals=3,
    instructions=[
        ("LOAD_CONST", 0),     # 0:  push 1
        ("STORE_LOCAL", 1),    # 1:  result = 1
        ("LOAD_CONST", 1),     # 2:  push 1
        ("STORE_LOCAL", 2),    # 3:  i = 1
        # loop head (ip = 4):
        ("LOAD_LOCAL", 2),     # 4:  push i
        ("LOAD_LOCAL", 0),     # 5:  push n
        ("COMPARE_LT", ),      # 6:  push (i < n+1 ?) ... actually we'll test i <= n via i < n+1
        # We will use i < n+1 by recomputing: actually, simpler: compare i to n with COMPARE_LT,
        # then invert... easier: use another layout. See below.
        ("JUMP_IF_FALSE", 16), # 7:  if not (i < n+1): goto end
        ("LOAD_LOCAL", 1),     # 8:  push result
        ("LOAD_LOCAL", 2),     # 9:  push i
        ("BINARY_MUL", ),      # 10: push result * i
        ("STORE_LOCAL", 1),    # 11: result = result * i
        ("LOAD_LOCAL", 2),     # 12: push i
        ("LOAD_CONST", 1),     # 13: push 1
        ("BINARY_ADD", ),      # 14: push i + 1
        ("STORE_LOCAL", 2),    # 15: i = i + 1
        ("JUMP", 4),           # 16: goto loop head  <-- wait, this is wrong; see note
        # end:
        ("LOAD_LOCAL", 1),     # 17: push result
        ("RETURN", ),          # 18: return result
    ],
)
```

The comment blocks are not quite right above because hand-assembling loops is fiddly — that is part of the exercise. The tests give you a helper that builds a correct factorial program end-to-end, which you'll pass once `run()` works. Do not worry about producing pretty bytecode by hand.

## Tracing format

When `trace=True`, each executed instruction prints one line to stdout:

```
ip=0 LOAD_CONST (0,)  stack=[1]
ip=1 STORE_LOCAL (1,)  stack=[]
ip=2 LOAD_CONST (1,)  stack=[1]
...
```

Format, precisely:

```
ip=<int> <OPCODE> (<arg1>, <arg2>, ...)  stack=<repr of stack list>
```

Notes:

- Use the opcode name exactly as written in the instruction tuple.
- The argument tuple is the instruction tuple with the opcode dropped — so `("LOAD_CONST", 0)` traces as `LOAD_CONST (0,)`. Zero-arg opcodes like `BINARY_ADD` trace as `BINARY_ADD ()`.
- Two spaces separate the args tuple and `stack=`.
- The stack is printed *after* the step's effect.
- Use `repr` for the stack so that strings appear quoted.

## Hints

Try the exercise before opening these.

<details>
<summary>Hint 1 — dispatch shape</summary>

The cleanest form of the main loop is a `while True:` that fetches `program.instructions[ip]`, destructures it into `opcode, *args`, and matches on `opcode`. A long `if / elif` chain is fine and reads well; `match` statements are also fine. Don't over-engineer this — CPython itself uses a giant switch.

</details>

<details>
<summary>Hint 2 — who advances `ip`?</summary>

The simplest convention: advance `ip += 1` at the *top* of each loop iteration, and let jump opcodes explicitly overwrite `ip` to the target. Or: advance at the bottom, and have jumps set `ip = target - 1` so the post-step increment lands correctly. Either works; pick one and be consistent. Do not mix the two — that's how off-by-one bugs appear.

</details>

<details>
<summary>Hint 3 — stack effect of binary ops</summary>

The first value pushed becomes deeper in the stack. So for `a + b`, you push `a` first, then `b`, and `BINARY_ADD` pops `b` off the top, then `a`, then pushes `a + b`. If your tests for subtraction and compare come out reversed, you probably popped in the wrong order.

</details>

<details>
<summary>Hint 4 — the CALL pseudo-op</summary>

For `("CALL", n)`: pop `n` arguments (in reverse order — the top of the stack is the last argument), then pop one more value that is the callable itself, then push `callable(*args)`. The tests only exercise `CALL` with Python builtins like `abs` and `max`, loaded via `LOAD_CONST`.

</details>

## Reference

See the lecture for concept refreshers on bytecode and VMs: `../../content/modules/36-cpython-internals-lite/`.
