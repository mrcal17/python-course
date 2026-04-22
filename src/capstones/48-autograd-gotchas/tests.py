from __future__ import annotations

import math

import pytest
import torch
from torch import nn

from starter import (
    assert_shape,
    ema_update,
    freeze_params,
    grad_checkpoint,
    safe_batch_log,
    safe_log,
    watch_memory,
)


# ---------- safe_log ----------

def test_safe_log_returns_float():
    t = torch.tensor(1.5)
    out = safe_log(t)
    assert isinstance(out, float)


def test_safe_log_value_correct():
    t = torch.tensor(3.25)
    assert safe_log(t) == 3.25


def test_safe_log_does_not_retain_graph():
    x = torch.tensor(2.0, requires_grad=True)
    metric = (x * 3).sum()
    assert metric.grad_fn is not None  # sanity
    out = safe_log(metric)
    # A Python float holds no graph reference, but more importantly we verify
    # the returned value is the bare scalar, not something tensor-like.
    assert isinstance(out, float)
    assert out == 6.0


def test_safe_log_works_on_tensor_with_grad():
    # Even when the input tensor carries a grad_fn, safe_log must not raise
    # and must produce the correct scalar.
    x = torch.ones(3, requires_grad=True)
    scalar = (x ** 2).sum()
    assert safe_log(scalar) == 3.0


# ---------- safe_batch_log ----------

def test_safe_batch_log_returns_dict_of_floats():
    d = {"loss": torch.tensor(1.0), "acc": torch.tensor(0.5)}
    out = safe_batch_log(d)
    assert set(out.keys()) == {"loss", "acc"}
    assert all(isinstance(v, float) for v in out.values())


def test_safe_batch_log_preserves_values():
    d = {"a": torch.tensor(1.5), "b": torch.tensor(-2.25), "c": torch.tensor(0.0)}
    out = safe_batch_log(d)
    assert out == {"a": 1.5, "b": -2.25, "c": 0.0}


def test_safe_batch_log_with_grad_tensors():
    x = torch.tensor(4.0, requires_grad=True)
    y = torch.tensor(5.0, requires_grad=True)
    d = {"x_sq": (x * x), "y_sq": (y * y)}
    assert d["x_sq"].grad_fn is not None  # sanity
    out = safe_batch_log(d)
    assert out == {"x_sq": 16.0, "y_sq": 25.0}


def test_safe_batch_log_empty_dict():
    assert safe_batch_log({}) == {}


# ---------- freeze_params ----------

def test_freeze_params_sets_all_to_false():
    m = nn.Linear(3, 4)
    assert all(p.requires_grad for p in m.parameters())  # sanity
    freeze_params(m)
    assert all(not p.requires_grad for p in m.parameters())


def test_freeze_params_restore_brings_back_true():
    m = nn.Linear(3, 4)
    undo = freeze_params(m)
    assert all(not p.requires_grad for p in m.parameters())
    undo()
    assert all(p.requires_grad for p in m.parameters())


def test_freeze_params_restore_preserves_already_frozen():
    m = nn.Linear(3, 4)
    # Pre-freeze one parameter; after freeze/restore it should stay False.
    list(m.parameters())[0].requires_grad = False
    before = [p.requires_grad for p in m.parameters()]
    undo = freeze_params(m)
    assert all(not p.requires_grad for p in m.parameters())
    undo()
    after = [p.requires_grad for p in m.parameters()]
    assert before == after


def test_freeze_params_does_not_wrap_no_grad():
    # After calling freeze_params, the global autograd state should be
    # unchanged. We verify by creating a tensor with requires_grad=True
    # outside the module and checking that ops on it still build a graph.
    m = nn.Linear(3, 4)
    freeze_params(m)
    x = torch.randn(2, requires_grad=True)
    y = x * 2
    assert y.grad_fn is not None


# ---------- ema_update ----------

def test_ema_update_basic_math():
    ema = torch.tensor([0.0, 0.0, 0.0])
    new = torch.tensor([1.0, 1.0, 1.0])
    out = ema_update(ema, new, decay=0.9)
    # 0.9 * 0 + 0.1 * 1 = 0.1
    assert torch.allclose(out, torch.tensor([0.1, 0.1, 0.1]))


def test_ema_update_no_graph_even_with_grad_inputs():
    new = torch.ones(3, requires_grad=True)
    ema = torch.zeros(3)
    out = ema_update(ema, new, decay=0.5)
    assert out.grad_fn is None


def test_ema_update_does_not_mutate_inputs():
    ema = torch.tensor([1.0, 2.0, 3.0])
    new = torch.tensor([4.0, 5.0, 6.0])
    ema_before = ema.clone()
    new_before = new.clone()
    _ = ema_update(ema, new, decay=0.7)
    assert torch.equal(ema, ema_before)
    assert torch.equal(new, new_before)


def test_ema_convergence_over_100_steps():
    # With decay=0.9 and constant input 10.0, the EMA should converge toward 10.
    ema = torch.tensor([0.0])
    target = torch.tensor([10.0])
    for _ in range(100):
        ema = ema_update(ema, target, decay=0.9)
    # 100 steps is plenty: (1 - 0.9^100) * 10 ~= 10.0 to many decimals
    assert torch.allclose(ema, target, atol=1e-3)


def test_ema_update_with_decay_one_keeps_ema():
    ema = torch.tensor([7.0, 8.0])
    new = torch.tensor([100.0, 100.0])
    out = ema_update(ema, new, decay=1.0)
    assert torch.allclose(out, ema)


def test_ema_update_with_decay_zero_equals_new():
    ema = torch.tensor([7.0, 8.0])
    new = torch.tensor([1.0, 2.0])
    out = ema_update(ema, new, decay=0.0)
    assert torch.allclose(out, new)


# ---------- grad_checkpoint ----------

def test_grad_checkpoint_forward_matches_direct_call():
    def f(a, b):
        return (a * b).sum()

    a = torch.randn(4, requires_grad=True)
    b = torch.randn(4, requires_grad=True)
    expected = f(a, b)
    got = grad_checkpoint(f, a, b)
    assert torch.allclose(got, expected)


def test_grad_checkpoint_is_differentiable_end_to_end():
    def f(a):
        return (a ** 2).sum()

    a = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)
    out = grad_checkpoint(f, a)
    out.backward()
    # gradient of sum(a**2) w.r.t. a is 2*a
    assert torch.allclose(a.grad, 2 * torch.tensor([1.0, 2.0, 3.0]))


# ---------- assert_shape ----------

def test_assert_shape_match_returns_none():
    x = torch.zeros(2, 3)
    assert assert_shape(x, (2, 3)) is None


def test_assert_shape_mismatch_raises_value_error():
    x = torch.zeros(2, 3)
    with pytest.raises(ValueError):
        assert_shape(x, (3, 2))


def test_assert_shape_error_message_has_both_shapes():
    x = torch.zeros(2, 3)
    try:
        assert_shape(x, (4, 5))
    except ValueError as e:
        msg = str(e)
        assert "(2, 3)" in msg
        assert "(4, 5)" in msg
        return
    raise AssertionError("expected ValueError")


def test_assert_shape_does_not_raise_assertion_error():
    # Spec says ValueError specifically, not AssertionError (which gets
    # stripped by `python -O`).
    x = torch.zeros(2, 3)
    try:
        assert_shape(x, (3, 2))
    except ValueError:
        return
    except AssertionError:
        raise AssertionError("used AssertionError instead of ValueError")
    raise AssertionError("no error raised")


def test_assert_shape_many_dims():
    x = torch.zeros(1, 2, 3, 4)
    assert assert_shape(x, (1, 2, 3, 4)) is None


# ---------- watch_memory ----------

def test_watch_memory_works_as_context_manager():
    with watch_memory("test") as w:
        # Allocate something small; we don't care about the value, just that
        # the block executes without error.
        _ = torch.zeros(16)
    assert hasattr(w, "peak_bytes")


def test_watch_memory_peak_bytes_is_int():
    with watch_memory("test") as w:
        _ = torch.zeros(16)
    assert isinstance(w.peak_bytes, int)


def test_watch_memory_cpu_only_is_noop():
    # On CPU-only machines, peak_bytes should be 0.
    if torch.cuda.is_available():
        pytest.skip("CUDA present; CPU-only no-op check not applicable")
    with watch_memory("test") as w:
        _ = torch.zeros(1024)
    assert w.peak_bytes == 0


def test_watch_memory_label_is_stored():
    with watch_memory("my_block") as w:
        pass
    assert w.label == "my_block"


# ---------- integration: freeze + ema + safe_log ----------

def test_integration_freeze_ema_log():
    # Simulate a small training setup: freeze a module, update an EMA of
    # its weights, and log a scalar derived from them — all graph-safely.
    m = nn.Linear(2, 2)
    undo = freeze_params(m)
    w = next(m.parameters())
    ema = torch.zeros_like(w)
    for _ in range(10):
        ema = ema_update(ema, w.detach(), decay=0.9)
    scalar = (ema * ema).sum()
    logged = safe_log(scalar)
    assert isinstance(logged, float)
    assert ema.grad_fn is None
    undo()
    assert all(p.requires_grad for p in m.parameters())
