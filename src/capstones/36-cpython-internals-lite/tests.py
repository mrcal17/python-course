from __future__ import annotations

from starter import Program, run


# ---------- LOAD_CONST / RETURN ----------

def test_load_const_and_return_single_int():
    p = Program(
        instructions=[("LOAD_CONST", 0), ("RETURN",)],
        consts=[42],
        num_locals=0,
    )
    assert run(p) == 42


def test_load_const_and_return_string():
    p = Program(
        instructions=[("LOAD_CONST", 0), ("RETURN",)],
        consts=["hello"],
        num_locals=0,
    )
    assert run(p) == "hello"


def test_no_return_yields_none():
    # Program ends because its last instruction does not RETURN -- we expect None.
    # To make this well-defined, we build a program that LOADs a const but then
    # "runs out" via an unconditional RETURN with nothing on the stack.
    p = Program(
        instructions=[("RETURN",)],
        consts=[],
        num_locals=0,
    )
    assert run(p) is None


# ---------- LOAD_LOCAL / STORE_LOCAL ----------

def test_load_local_reads_args():
    p = Program(
        instructions=[("LOAD_LOCAL", 0), ("RETURN",)],
        consts=[],
        num_locals=1,
    )
    assert run(p, args=[7]) == 7


def test_load_local_multiple_slots():
    # Push locals[1], return it.
    p = Program(
        instructions=[("LOAD_LOCAL", 1), ("RETURN",)],
        consts=[],
        num_locals=2,
    )
    assert run(p, args=[10, 20]) == 20


def test_store_local_and_reload():
    # store 99 into slot 0, then reload it and return
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),
            ("STORE_LOCAL", 0),
            ("LOAD_LOCAL", 0),
            ("RETURN",),
        ],
        consts=[99],
        num_locals=1,
    )
    assert run(p) == 99


# ---------- Arithmetic ----------

def test_binary_add_two_consts():
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),
            ("LOAD_CONST", 1),
            ("BINARY_ADD",),
            ("RETURN",),
        ],
        consts=[3, 4],
        num_locals=0,
    )
    assert run(p) == 7


def test_binary_sub_order_matters():
    # Computes 10 - 3 = 7 (not 3 - 10).
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),   # push 10
            ("LOAD_CONST", 1),   # push 3
            ("BINARY_SUB",),     # 10 - 3
            ("RETURN",),
        ],
        consts=[10, 3],
        num_locals=0,
    )
    assert run(p) == 7


def test_binary_mul():
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),
            ("LOAD_CONST", 1),
            ("BINARY_MUL",),
            ("RETURN",),
        ],
        consts=[6, 7],
        num_locals=0,
    )
    assert run(p) == 42


def test_arithmetic_chain():
    # (2 + 3) * 4 = 20
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),   # 2
            ("LOAD_CONST", 1),   # 3
            ("BINARY_ADD",),     # 5
            ("LOAD_CONST", 2),   # 4
            ("BINARY_MUL",),     # 20
            ("RETURN",),
        ],
        consts=[2, 3, 4],
        num_locals=0,
    )
    assert run(p) == 20


# ---------- Comparisons ----------

def test_compare_lt_true():
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),   # 3
            ("LOAD_CONST", 1),   # 5
            ("COMPARE_LT",),     # 3 < 5
            ("RETURN",),
        ],
        consts=[3, 5],
        num_locals=0,
    )
    assert run(p) is True


def test_compare_lt_false():
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),   # 5
            ("LOAD_CONST", 1),   # 3
            ("COMPARE_LT",),     # 5 < 3
            ("RETURN",),
        ],
        consts=[5, 3],
        num_locals=0,
    )
    assert run(p) is False


def test_compare_lt_equal_is_false():
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),
            ("LOAD_CONST", 0),
            ("COMPARE_LT",),
            ("RETURN",),
        ],
        consts=[4],
        num_locals=0,
    )
    assert run(p) is False


# ---------- Conditionals via JUMP_IF_FALSE ----------

def test_jump_if_false_does_jump():
    # Push False, then JUMP_IF_FALSE to the RETURN of const 2 (skipping const 1).
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),       # 0: push False
            ("JUMP_IF_FALSE", 4),    # 1: jump to ip=4 (the 'else' branch)
            ("LOAD_CONST", 1),       # 2: push "then"
            ("RETURN",),             # 3: return "then"
            ("LOAD_CONST", 2),       # 4: push "else"
            ("RETURN",),             # 5: return "else"
        ],
        consts=[False, "then", "else"],
        num_locals=0,
    )
    assert run(p) == "else"


def test_jump_if_false_does_not_jump_when_true():
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),       # push True
            ("JUMP_IF_FALSE", 4),    # not taken
            ("LOAD_CONST", 1),       # push "then"
            ("RETURN",),
            ("LOAD_CONST", 2),
            ("RETURN",),
        ],
        consts=[True, "then", "else"],
        num_locals=0,
    )
    assert run(p) == "then"


def test_unconditional_jump():
    # JUMP past a RETURN of the "wrong" value into a RETURN of the "right" value.
    p = Program(
        instructions=[
            ("JUMP", 3),             # 0: skip ahead
            ("LOAD_CONST", 0),       # 1: (unreachable)
            ("RETURN",),             # 2: (unreachable)
            ("LOAD_CONST", 1),       # 3: push "good"
            ("RETURN",),             # 4: return "good"
        ],
        consts=["bad", "good"],
        num_locals=0,
    )
    assert run(p) == "good"


# ---------- Loops via JUMP ----------

def test_sum_1_to_n_via_loop():
    # Sum 1..n where n is in local 0. Result in local 1, counter i in local 2.
    # while i < n+1: result += i; i += 1
    # return result
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),       # 0: push 0
            ("STORE_LOCAL", 1),      # 1: result = 0
            ("LOAD_CONST", 1),       # 2: push 1
            ("STORE_LOCAL", 2),      # 3: i = 1
            # loop head (ip = 4): compute (i < n+1)
            ("LOAD_LOCAL", 2),       # 4: push i
            ("LOAD_LOCAL", 0),       # 5: push n
            ("LOAD_CONST", 1),       # 6: push 1
            ("BINARY_ADD",),         # 7: push n+1
            ("COMPARE_LT",),         # 8: i < n+1 ?
            ("JUMP_IF_FALSE", 19),   # 9: if false, goto end
            # body
            ("LOAD_LOCAL", 1),       # 10
            ("LOAD_LOCAL", 2),       # 11
            ("BINARY_ADD",),         # 12
            ("STORE_LOCAL", 1),      # 13 result += i
            ("LOAD_LOCAL", 2),       # 14
            ("LOAD_CONST", 1),       # 15
            ("BINARY_ADD",),         # 16
            ("STORE_LOCAL", 2),      # 17 i += 1
            ("JUMP", 4),             # 18 back to loop head
            # end
            ("LOAD_LOCAL", 1),       # 19 push result
            ("RETURN",),             # 20
        ],
        consts=[0, 1],
        num_locals=3,
    )
    assert run(p, args=[5]) == 15  # 1+2+3+4+5


def test_factorial_5():
    # Factorial via loop: result = 1; for i in 2..n: result *= i; return result
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),       # 0: push 1
            ("STORE_LOCAL", 1),      # 1: result = 1
            ("LOAD_CONST", 1),       # 2: push 2
            ("STORE_LOCAL", 2),      # 3: i = 2
            # head (ip=4): while i < n+1
            ("LOAD_LOCAL", 2),       # 4
            ("LOAD_LOCAL", 0),       # 5
            ("LOAD_CONST", 0),       # 6 push 1
            ("BINARY_ADD",),         # 7 n+1
            ("COMPARE_LT",),         # 8 i < n+1 ?
            ("JUMP_IF_FALSE", 19),   # 9
            # body
            ("LOAD_LOCAL", 1),       # 10
            ("LOAD_LOCAL", 2),       # 11
            ("BINARY_MUL",),         # 12
            ("STORE_LOCAL", 1),      # 13 result *= i
            ("LOAD_LOCAL", 2),       # 14
            ("LOAD_CONST", 0),       # 15 push 1
            ("BINARY_ADD",),         # 16
            ("STORE_LOCAL", 2),      # 17 i += 1
            ("JUMP", 4),             # 18
            # end
            ("LOAD_LOCAL", 1),       # 19
            ("RETURN",),             # 20
        ],
        consts=[1, 2],
        num_locals=3,
    )
    assert run(p, args=[5]) == 120


def test_factorial_0_is_1():
    # Same shape as above: with n=0, the loop condition (2 < 1) is False,
    # so we skip the loop entirely and return the initial result = 1.
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),
            ("STORE_LOCAL", 1),
            ("LOAD_CONST", 1),
            ("STORE_LOCAL", 2),
            ("LOAD_LOCAL", 2),
            ("LOAD_LOCAL", 0),
            ("LOAD_CONST", 0),
            ("BINARY_ADD",),
            ("COMPARE_LT",),
            ("JUMP_IF_FALSE", 19),
            ("LOAD_LOCAL", 1),
            ("LOAD_LOCAL", 2),
            ("BINARY_MUL",),
            ("STORE_LOCAL", 1),
            ("LOAD_LOCAL", 2),
            ("LOAD_CONST", 0),
            ("BINARY_ADD",),
            ("STORE_LOCAL", 2),
            ("JUMP", 4),
            ("LOAD_LOCAL", 1),
            ("RETURN",),
        ],
        consts=[1, 2],
        num_locals=3,
    )
    assert run(p, args=[0]) == 1


# ---------- CALL pseudo-op ----------

def test_call_builtin_abs():
    # push abs, push -7, CALL 1 -> 7
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),       # push abs
            ("LOAD_CONST", 1),       # push -7
            ("CALL", 1),             # abs(-7)
            ("RETURN",),
        ],
        consts=[abs, -7],
        num_locals=0,
    )
    assert run(p) == 7


def test_call_builtin_max_two_args():
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),       # push max
            ("LOAD_CONST", 1),       # push 3
            ("LOAD_CONST", 2),       # push 8
            ("CALL", 2),             # max(3, 8)
            ("RETURN",),
        ],
        consts=[max, 3, 8],
        num_locals=0,
    )
    assert run(p) == 8


def test_call_zero_args():
    def give_me_nine():
        return 9

    p = Program(
        instructions=[
            ("LOAD_CONST", 0),       # push callable
            ("CALL", 0),             # callable()
            ("RETURN",),
        ],
        consts=[give_me_nine],
        num_locals=0,
    )
    assert run(p) == 9


# ---------- PRINT ----------

def test_print_opcode(capsys):
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),
            ("PRINT",),
            ("RETURN",),
        ],
        consts=["hi"],
        num_locals=0,
    )
    # PRINT pops then prints; stack is empty when RETURN runs -> returns None.
    result = run(p)
    captured = capsys.readouterr().out
    assert "hi" in captured
    assert result is None


# ---------- Tracing ----------

def test_trace_prints_a_line_per_step(capsys):
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),
            ("RETURN",),
        ],
        consts=[1],
        num_locals=0,
    )
    run(p, trace=True)
    captured = capsys.readouterr().out
    # Exactly two executed instructions: LOAD_CONST and RETURN. Both should be
    # in the trace.
    assert "LOAD_CONST" in captured
    assert "RETURN" in captured


def test_trace_includes_ip_and_stack(capsys):
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),
            ("RETURN",),
        ],
        consts=[42],
        num_locals=0,
    )
    run(p, trace=True)
    captured = capsys.readouterr().out
    assert "ip=0" in captured
    assert "ip=1" in captured
    assert "stack=" in captured


def test_trace_shows_stack_after_load_const(capsys):
    # After executing LOAD_CONST 0 at ip=0, stack should contain [42].
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),
            ("RETURN",),
        ],
        consts=[42],
        num_locals=0,
    )
    run(p, trace=True)
    out = capsys.readouterr().out
    lines = [ln for ln in out.splitlines() if "ip=0" in ln]
    assert lines, "expected a trace line for ip=0"
    assert "[42]" in lines[0]


def test_trace_can_be_disabled(capsys):
    p = Program(
        instructions=[
            ("LOAD_CONST", 0),
            ("RETURN",),
        ],
        consts=[1],
        num_locals=0,
    )
    run(p, trace=False)
    captured = capsys.readouterr().out
    # Default trace=False must produce no output.
    assert "LOAD_CONST" not in captured
    assert "ip=" not in captured
