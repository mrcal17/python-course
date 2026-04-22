"""Tests for Module 45 capstone.

Three categories:
  1. Correctness — outputs match messy.py to atol=1e-5 on fixed-seed inputs.
  2. Line-count gate — clean.py has fewer than 50 non-blank non-comment lines.
  3. Banned-method grep — no .view(, .reshape(, .permute(, or .transpose( in clean.py.
"""
from __future__ import annotations

import os
import re

import torch

from clean import attention_block as clean_attention_block
from messy import attention_block as messy_attention_block


HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN_PATH = os.path.join(HERE, "clean.py")


# ---------- helpers ----------

def _seeded_inputs(B: int, N: int, D: int, H: int, seed: int = 0):
    """Produce the full argument tuple with a deterministic seed."""
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(B, N, D, generator=g)
    Wq = torch.randn(D, D, generator=g) / (D ** 0.5)
    Wk = torch.randn(D, D, generator=g) / (D ** 0.5)
    Wv = torch.randn(D, D, generator=g) / (D ** 0.5)
    Wo = torch.randn(D, D, generator=g) / (D ** 0.5)
    W1 = torch.randn(D, 4 * D, generator=g) / (D ** 0.5)
    W2 = torch.randn(4 * D, D, generator=g) / (D ** 0.5)
    ln_gamma = torch.ones(D)
    ln_beta = torch.zeros(D)
    return x, Wq, Wk, Wv, Wo, W1, W2, ln_gamma, ln_beta, H


def _assert_matches(args, atol: float = 1e-5):
    ref = messy_attention_block(*args)
    got = clean_attention_block(*args)
    assert got.shape == ref.shape, f"shape mismatch: clean={got.shape}, messy={ref.shape}"
    assert torch.allclose(got, ref, atol=atol, rtol=1e-4), (
        f"value mismatch: max abs diff = {(got - ref).abs().max().item()}"
    )


def _count_code_lines(path: str) -> int:
    """Count non-blank, non-comment source lines. A line counts if, after stripping,
    it is non-empty and does not start with '#'."""
    total = 0
    in_block = False
    block_quote = None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\n").strip()
            # Crude but adequate triple-quoted docstring/comment handling.
            if in_block:
                if block_quote in line:
                    in_block = False
                continue
            if line.startswith('"""') or line.startswith("'''"):
                quote = line[:3]
                # Single-line triple-quoted string?
                if line.count(quote) >= 2:
                    continue
                in_block = True
                block_quote = quote
                continue
            if not line:
                continue
            if line.startswith("#"):
                continue
            total += 1
    return total


def _read_clean_source() -> str:
    with open(CLEAN_PATH, encoding="utf-8") as f:
        return f.read()


def _read_clean_code_only() -> str:
    """Return clean.py's source with comments and triple-quoted docstrings removed,
    so banned-method checks only see actual executable code."""
    lines = []
    in_block = False
    block_quote = None
    with open(CLEAN_PATH, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\n")
            stripped = line.strip()
            if in_block:
                if block_quote in stripped:
                    in_block = False
                continue
            if stripped.startswith('"""') or stripped.startswith("'''"):
                quote = stripped[:3]
                if stripped.count(quote) >= 2:
                    continue  # single-line docstring
                in_block = True
                block_quote = quote
                continue
            # strip trailing `# ...` comment
            if "#" in line:
                # naive: cut at first '#' not inside a string. For our simple
                # starter/solution we don't need string-aware handling.
                line = line.split("#", 1)[0]
            if line.strip():
                lines.append(line)
    return "\n".join(lines)


# ---------- correctness: shape ----------

def test_output_shape_small():
    args = _seeded_inputs(B=2, N=5, D=8, H=2)
    out = clean_attention_block(*args)
    assert out.shape == (2, 8)


def test_output_shape_batch_one():
    args = _seeded_inputs(B=1, N=7, D=16, H=4)
    out = clean_attention_block(*args)
    assert out.shape == (1, 16)


def test_output_shape_many_heads():
    args = _seeded_inputs(B=3, N=6, D=32, H=8)
    out = clean_attention_block(*args)
    assert out.shape == (3, 32)


def test_output_shape_d_equal_heads():
    # d_head = 1
    args = _seeded_inputs(B=2, N=4, D=4, H=4)
    out = clean_attention_block(*args)
    assert out.shape == (2, 4)


def test_output_shape_single_head():
    args = _seeded_inputs(B=2, N=5, D=8, H=1)
    out = clean_attention_block(*args)
    assert out.shape == (2, 8)


# ---------- correctness: values match messy.py ----------

def test_matches_messy_small():
    args = _seeded_inputs(B=2, N=5, D=8, H=2, seed=0)
    _assert_matches(args)


def test_matches_messy_seed_1():
    args = _seeded_inputs(B=2, N=5, D=8, H=2, seed=1)
    _assert_matches(args)


def test_matches_messy_seed_42():
    args = _seeded_inputs(B=2, N=5, D=8, H=2, seed=42)
    _assert_matches(args)


def test_matches_messy_batch_1():
    args = _seeded_inputs(B=1, N=7, D=16, H=4, seed=0)
    _assert_matches(args)


def test_matches_messy_batch_4():
    args = _seeded_inputs(B=4, N=3, D=12, H=3, seed=7)
    _assert_matches(args)


def test_matches_messy_d16_h2():
    args = _seeded_inputs(B=2, N=4, D=16, H=2, seed=2)
    _assert_matches(args)


def test_matches_messy_d32_h8():
    args = _seeded_inputs(B=2, N=6, D=32, H=8, seed=3)
    _assert_matches(args)


def test_matches_messy_single_head():
    args = _seeded_inputs(B=2, N=5, D=8, H=1, seed=5)
    _assert_matches(args)


def test_matches_messy_d_per_head_one():
    args = _seeded_inputs(B=2, N=4, D=4, H=4, seed=6)
    _assert_matches(args)


def test_matches_messy_long_sequence():
    args = _seeded_inputs(B=2, N=20, D=16, H=4, seed=11)
    _assert_matches(args)


def test_matches_messy_n_equals_one():
    args = _seeded_inputs(B=3, N=1, D=8, H=2, seed=13)
    _assert_matches(args)


def test_matches_messy_with_nontrivial_layer_norm():
    # Perturb ln_gamma and ln_beta away from their identity values.
    args = list(_seeded_inputs(B=2, N=5, D=8, H=2, seed=17))
    args[7] = torch.linspace(0.5, 1.5, 8)   # ln_gamma
    args[8] = torch.linspace(-0.2, 0.2, 8)  # ln_beta
    _assert_matches(tuple(args))


def test_matches_messy_twice_is_deterministic():
    # Running the clean implementation twice on the same inputs should give bit-identical output.
    args = _seeded_inputs(B=2, N=5, D=8, H=2, seed=0)
    a = clean_attention_block(*args)
    b = clean_attention_block(*args)
    assert torch.equal(a, b)


def test_matches_messy_big():
    args = _seeded_inputs(B=4, N=10, D=24, H=6, seed=23)
    _assert_matches(args)


# ---------- output dtype / device sanity ----------

def test_output_dtype_float32():
    args = _seeded_inputs(B=2, N=5, D=8, H=2)
    out = clean_attention_block(*args)
    assert out.dtype == torch.float32


def test_output_is_finite():
    args = _seeded_inputs(B=2, N=5, D=8, H=2, seed=99)
    out = clean_attention_block(*args)
    assert torch.isfinite(out).all()


# ---------- line-count gate ----------

def test_clean_under_fifty_lines():
    n = _count_code_lines(CLEAN_PATH)
    assert n < 50, f"clean.py has {n} non-blank non-comment lines (must be < 50)"


# ---------- banned-method grep ----------

def test_no_view_in_clean():
    src = _read_clean_code_only()
    assert ".view(" not in src, "clean.py must not use .view(; use einops.rearrange instead."


def test_no_reshape_in_clean():
    src = _read_clean_code_only()
    assert ".reshape(" not in src, "clean.py must not use .reshape(; use einops.rearrange instead."


def test_no_permute_in_clean():
    src = _read_clean_code_only()
    assert ".permute(" not in src, "clean.py must not use .permute(; use einops.rearrange instead."


def test_no_transpose_in_clean():
    src = _read_clean_code_only()
    assert ".transpose(" not in src, "clean.py must not use .transpose(; use einops.rearrange instead."


def test_uses_einsum_or_einops():
    # Encourage the intended solution: at least one of torch.einsum / rearrange / reduce / repeat.
    src = _read_clean_code_only()
    uses_einsum = "einsum(" in src
    uses_einops = re.search(r"\b(rearrange|reduce|repeat)\s*\(", src) is not None
    assert uses_einsum or uses_einops, (
        "clean.py should use torch.einsum and/or einops.rearrange/reduce/repeat."
    )
