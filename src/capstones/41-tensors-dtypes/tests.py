"""Tests for the TensorInspector capstone.

Covers each method on a variety of inputs: CPU tensor, non-contiguous via
transpose, tensor with grad, leaf vs non-leaf, already-target dtype/device.
"""
from __future__ import annotations

import numpy as np
import pytest
import torch

from starter import TensorInspector


# ---------- helpers ----------

CUDA_AVAILABLE = torch.cuda.is_available()
skip_no_cuda = pytest.mark.skipif(not CUDA_AVAILABLE, reason="CUDA not available")


# ---------- inspect ----------

def test_inspect_returns_dict():
    t = torch.zeros(3, 4)
    report = TensorInspector.inspect(t)
    assert isinstance(report, dict)


def test_inspect_required_keys():
    t = torch.zeros(3, 4)
    report = TensorInspector.inspect(t)
    required = {"shape", "dtype", "device", "contiguous",
                "requires_grad", "is_leaf", "size_bytes"}
    assert required.issubset(set(report.keys()))


def test_inspect_shape_is_tuple():
    t = torch.zeros(3, 4, 5)
    report = TensorInspector.inspect(t)
    assert tuple(report["shape"]) == (3, 4, 5)


def test_inspect_dtype_float32_default():
    t = torch.zeros(3)
    report = TensorInspector.inspect(t)
    assert report["dtype"] == torch.float32


def test_inspect_dtype_int64_arange():
    t = torch.arange(5)
    report = TensorInspector.inspect(t)
    assert report["dtype"] == torch.int64


def test_inspect_device_cpu():
    t = torch.zeros(3)
    report = TensorInspector.inspect(t)
    assert torch.device(report["device"]).type == "cpu"


def test_inspect_contiguous_true_for_fresh_tensor():
    t = torch.arange(12).reshape(3, 4)
    report = TensorInspector.inspect(t)
    assert report["contiguous"] is True


def test_inspect_contiguous_false_for_transpose():
    t = torch.arange(12).reshape(3, 4).T
    report = TensorInspector.inspect(t)
    assert report["contiguous"] is False


def test_inspect_requires_grad_false_default():
    t = torch.zeros(3)
    report = TensorInspector.inspect(t)
    assert report["requires_grad"] is False


def test_inspect_requires_grad_true_when_set():
    t = torch.zeros(3, requires_grad=True)
    report = TensorInspector.inspect(t)
    assert report["requires_grad"] is True


def test_inspect_is_leaf_for_constructed_tensor():
    t = torch.zeros(3, requires_grad=True)
    report = TensorInspector.inspect(t)
    assert report["is_leaf"] is True


def test_inspect_is_leaf_false_for_op_result():
    x = torch.zeros(3, requires_grad=True)
    y = x * 2
    report = TensorInspector.inspect(y)
    assert report["is_leaf"] is False


def test_inspect_size_bytes_float32():
    t = torch.zeros(10, dtype=torch.float32)
    report = TensorInspector.inspect(t)
    # 10 elements * 4 bytes each
    assert report["size_bytes"] == 40


def test_inspect_size_bytes_int64():
    t = torch.arange(5)  # int64
    report = TensorInspector.inspect(t)
    assert report["size_bytes"] == 40  # 5 * 8


def test_inspect_size_bytes_is_nonneg_int():
    t = torch.zeros(3, 4)
    report = TensorInspector.inspect(t)
    assert isinstance(report["size_bytes"], int)
    assert report["size_bytes"] >= 0


# ---------- safe_to_numpy ----------

def test_safe_to_numpy_plain_cpu_tensor():
    t = torch.tensor([1.0, 2.0, 3.0])
    arr = TensorInspector.safe_to_numpy(t)
    assert isinstance(arr, np.ndarray)
    assert arr.tolist() == [1.0, 2.0, 3.0]


def test_safe_to_numpy_grad_tensor():
    t = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)
    arr = TensorInspector.safe_to_numpy(t)
    assert isinstance(arr, np.ndarray)
    assert arr.tolist() == [1.0, 2.0, 3.0]


def test_safe_to_numpy_non_leaf_tensor():
    x = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)
    y = x * 2
    arr = TensorInspector.safe_to_numpy(y)
    assert isinstance(arr, np.ndarray)
    assert arr.tolist() == [2.0, 4.0, 6.0]


def test_safe_to_numpy_non_contiguous_transpose():
    t = torch.arange(12, dtype=torch.float32).reshape(3, 4).T
    arr = TensorInspector.safe_to_numpy(t)
    assert isinstance(arr, np.ndarray)
    assert arr.shape == (4, 3)
    # Verify the values match the transposed logical view
    expected = torch.arange(12, dtype=torch.float32).reshape(3, 4).T.contiguous().numpy()
    np.testing.assert_array_equal(arr, expected)


def test_safe_to_numpy_preserves_dtype():
    t = torch.zeros(3, dtype=torch.float64)
    arr = TensorInspector.safe_to_numpy(t)
    assert arr.dtype == np.float64


@skip_no_cuda
def test_safe_to_numpy_cuda_tensor():
    t = torch.tensor([1.0, 2.0, 3.0], device="cuda")
    arr = TensorInspector.safe_to_numpy(t)
    assert isinstance(arr, np.ndarray)
    assert arr.tolist() == [1.0, 2.0, 3.0]


@skip_no_cuda
def test_safe_to_numpy_cuda_grad_tensor():
    t = torch.tensor([1.0, 2.0, 3.0], device="cuda", requires_grad=True)
    arr = TensorInspector.safe_to_numpy(t)
    assert arr.tolist() == [1.0, 2.0, 3.0]


# ---------- safe_clone ----------

def test_safe_clone_independent_buffer():
    t = torch.tensor([1.0, 2.0, 3.0])
    c = TensorInspector.safe_clone(t)
    c[0] = 99
    assert t[0].item() == 1.0  # original untouched


def test_safe_clone_is_leaf_from_non_leaf():
    x = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)
    y = x * 2                      # non-leaf
    c = TensorInspector.safe_clone(y)
    assert c.is_leaf is True


def test_safe_clone_preserves_requires_grad_default():
    t = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)
    c = TensorInspector.safe_clone(t)
    assert c.requires_grad is True
    assert c.is_leaf is True


def test_safe_clone_preserves_requires_grad_false_default():
    t = torch.tensor([1.0, 2.0, 3.0])
    c = TensorInspector.safe_clone(t)
    assert c.requires_grad is False
    assert c.is_leaf is True


def test_safe_clone_explicit_requires_grad_true():
    t = torch.tensor([1.0, 2.0, 3.0])
    c = TensorInspector.safe_clone(t, requires_grad=True)
    assert c.requires_grad is True
    assert c.is_leaf is True


def test_safe_clone_explicit_requires_grad_false():
    t = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)
    c = TensorInspector.safe_clone(t, requires_grad=False)
    assert c.requires_grad is False
    assert c.is_leaf is True


def test_safe_clone_values_match():
    t = torch.tensor([[1.0, 2.0], [3.0, 4.0]])
    c = TensorInspector.safe_clone(t)
    assert torch.equal(c, t)


def test_safe_clone_dtype_preserved():
    t = torch.tensor([1, 2, 3], dtype=torch.int32)
    c = TensorInspector.safe_clone(t)
    assert c.dtype == torch.int32


def test_safe_clone_shape_preserved():
    t = torch.zeros(2, 3, 4)
    c = TensorInspector.safe_clone(t)
    assert tuple(c.shape) == (2, 3, 4)


# ---------- ensure_dtype ----------

def test_ensure_dtype_noop_returns_same_object():
    t = torch.zeros(3, dtype=torch.float32)
    result = TensorInspector.ensure_dtype(t, torch.float32)
    assert result is t


def test_ensure_dtype_casts_float32_to_float64():
    t = torch.zeros(3, dtype=torch.float32)
    result = TensorInspector.ensure_dtype(t, torch.float64)
    assert result.dtype == torch.float64
    assert result is not t


def test_ensure_dtype_casts_int64_to_float32():
    t = torch.arange(4)
    result = TensorInspector.ensure_dtype(t, torch.float32)
    assert result.dtype == torch.float32
    assert result.tolist() == [0.0, 1.0, 2.0, 3.0]


def test_ensure_dtype_idempotent():
    t = torch.arange(4)
    once = TensorInspector.ensure_dtype(t, torch.float32)
    twice = TensorInspector.ensure_dtype(once, torch.float32)
    assert twice is once


# ---------- ensure_device ----------

def test_ensure_device_noop_cpu_returns_same_object():
    t = torch.zeros(3)
    result = TensorInspector.ensure_device(t, "cpu")
    assert result is t


def test_ensure_device_noop_torch_device_returns_same_object():
    t = torch.zeros(3)
    result = TensorInspector.ensure_device(t, torch.device("cpu"))
    assert result is t


@skip_no_cuda
def test_ensure_device_cpu_to_cuda_moves():
    t = torch.zeros(3)
    result = TensorInspector.ensure_device(t, "cuda")
    assert result.device.type == "cuda"
    assert result is not t


@skip_no_cuda
def test_ensure_device_cuda_noop():
    t = torch.zeros(3, device="cuda")
    result = TensorInspector.ensure_device(t, "cuda")
    # On single-GPU systems, "cuda" resolves to cuda:0 and the move is a no-op;
    # torch returns the same object.
    assert result is t


@skip_no_cuda
def test_ensure_device_cuda_to_cpu_moves():
    t = torch.zeros(3, device="cuda")
    result = TensorInspector.ensure_device(t, "cpu")
    assert result.device.type == "cpu"
    assert result is not t
