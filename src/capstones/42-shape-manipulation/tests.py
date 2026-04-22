from __future__ import annotations

import pytest
import torch

from starter import ShapeOps


# ---------- batch_flatten ----------

def test_batch_flatten_4d_to_2d():
    x = torch.zeros(8, 3, 32, 32)
    out = ShapeOps.batch_flatten(x)
    assert out.shape == (8, 3 * 32 * 32)


def test_batch_flatten_3d_to_2d():
    x = torch.zeros(2, 5, 7)
    out = ShapeOps.batch_flatten(x)
    assert out.shape == (2, 35)


def test_batch_flatten_preserves_values():
    x = torch.arange(24, dtype=torch.float32).reshape(2, 3, 4)
    out = ShapeOps.batch_flatten(x)
    assert torch.equal(out[0], torch.arange(0, 12, dtype=torch.float32))
    assert torch.equal(out[1], torch.arange(12, 24, dtype=torch.float32))


def test_batch_flatten_1d_passthrough():
    x = torch.arange(10)
    out = ShapeOps.batch_flatten(x)
    assert out.shape == (10,)


# ---------- pair_with_other ----------

def test_pair_with_other_shape():
    a = torch.zeros(3, 5)
    b = torch.zeros(4, 5)
    out = ShapeOps.pair_with_other(a, b)
    assert out.shape == (3, 4, 10)


def test_pair_with_other_values():
    a = torch.tensor([[1.0, 2.0], [3.0, 4.0]])        # (2, 2)
    b = torch.tensor([[10.0, 20.0], [30.0, 40.0], [50.0, 60.0]])  # (3, 2)
    out = ShapeOps.pair_with_other(a, b)
    # out[0, 0] should be cat(a[0], b[0]) = [1, 2, 10, 20]
    assert torch.equal(out[0, 0], torch.tensor([1.0, 2.0, 10.0, 20.0]))
    # out[1, 2] should be cat(a[1], b[2]) = [3, 4, 50, 60]
    assert torch.equal(out[1, 2], torch.tensor([3.0, 4.0, 50.0, 60.0]))


def test_pair_with_other_raises_on_wrong_ndim():
    a = torch.zeros(3, 5, 2)  # 3D, not 2D
    b = torch.zeros(4, 5)
    with pytest.raises(ValueError):
        ShapeOps.pair_with_other(a, b)


def test_pair_with_other_raises_on_feature_mismatch():
    a = torch.zeros(3, 5)
    b = torch.zeros(4, 6)  # different feature dim
    with pytest.raises(ValueError):
        ShapeOps.pair_with_other(a, b)


# ---------- windows ----------

def test_windows_basic():
    x = torch.arange(10)
    out = ShapeOps.windows(x, window_size=3, stride=1)
    # num_windows = (10 - 3) // 1 + 1 = 8
    assert out.shape == (8, 3)
    assert torch.equal(out[0], torch.tensor([0, 1, 2]))
    assert torch.equal(out[-1], torch.tensor([7, 8, 9]))


def test_windows_stride_2():
    x = torch.arange(10)
    out = ShapeOps.windows(x, window_size=3, stride=2)
    # num_windows = (10 - 3) // 2 + 1 = 4
    assert out.shape == (4, 3)
    assert torch.equal(out[0], torch.tensor([0, 1, 2]))
    assert torch.equal(out[1], torch.tensor([2, 3, 4]))
    assert torch.equal(out[-1], torch.tensor([6, 7, 8]))


def test_windows_exact_fit():
    x = torch.arange(9)
    out = ShapeOps.windows(x, window_size=3, stride=3)
    assert out.shape == (3, 3)
    assert torch.equal(out[0], torch.tensor([0, 1, 2]))
    assert torch.equal(out[1], torch.tensor([3, 4, 5]))
    assert torch.equal(out[2], torch.tensor([6, 7, 8]))


def test_windows_raises_on_2d_input():
    x = torch.zeros(4, 5)
    with pytest.raises(ValueError):
        ShapeOps.windows(x, window_size=2, stride=1)


def test_windows_raises_when_window_larger_than_length():
    x = torch.arange(3)
    with pytest.raises(ValueError):
        ShapeOps.windows(x, window_size=5, stride=1)


def test_windows_raises_on_nonpositive_args():
    x = torch.arange(10)
    with pytest.raises(ValueError):
        ShapeOps.windows(x, window_size=3, stride=0)
    with pytest.raises(ValueError):
        ShapeOps.windows(x, window_size=0, stride=1)


# ---------- as_nhwc / as_nchw ----------

def test_as_nhwc_shape():
    x = torch.zeros(8, 3, 32, 32)    # NCHW
    out = ShapeOps.as_nhwc(x)
    assert out.shape == (8, 32, 32, 3)


def test_as_nchw_shape():
    x = torch.zeros(8, 32, 32, 3)    # NHWC
    out = ShapeOps.as_nchw(x)
    assert out.shape == (8, 3, 32, 32)


def test_nhwc_nchw_roundtrip():
    x = torch.randn(2, 3, 4, 5)       # treat as NCHW
    back = ShapeOps.as_nchw(ShapeOps.as_nhwc(x))
    assert torch.equal(back, x)


def test_nchw_nhwc_roundtrip():
    x = torch.randn(2, 4, 5, 3)       # treat as NHWC
    back = ShapeOps.as_nhwc(ShapeOps.as_nchw(x))
    assert torch.equal(back, x)


def test_as_nhwc_raises_on_3d():
    x = torch.zeros(3, 32, 32)
    with pytest.raises(ValueError):
        ShapeOps.as_nhwc(x)


def test_as_nchw_raises_on_5d():
    x = torch.zeros(8, 32, 32, 3, 2)
    with pytest.raises(ValueError):
        ShapeOps.as_nchw(x)


# ---------- group_channels ----------

def test_group_channels_basic():
    x = torch.zeros(2, 8, 4, 4)
    out = ShapeOps.group_channels(x, groups=4)
    assert out.shape == (2, 4, 2, 4, 4)


def test_group_channels_edge_group_counts():
    x = torch.zeros(2, 8, 4, 4)
    # groups=1 puts all channels in one group
    assert ShapeOps.group_channels(x, groups=1).shape == (2, 1, 8, 4, 4)
    # groups equal to channel count puts one channel per group
    assert ShapeOps.group_channels(x, groups=8).shape == (2, 8, 1, 4, 4)


def test_group_channels_raises_on_non_divisible():
    x = torch.zeros(2, 10, 4, 4)
    with pytest.raises(ValueError):
        ShapeOps.group_channels(x, groups=3)


def test_group_channels_raises_on_3d_input():
    x = torch.zeros(2, 8, 16)
    with pytest.raises(ValueError):
        ShapeOps.group_channels(x, groups=2)


def test_group_channels_preserves_values():
    x = torch.arange(2 * 4 * 3 * 3, dtype=torch.float32).reshape(2, 4, 3, 3)
    out = ShapeOps.group_channels(x, groups=2)
    assert out.shape == (2, 2, 2, 3, 3)
    # Element-count preservation
    assert out.numel() == x.numel()
    # The channel axis is split so channels [0, 1] become group 0 and
    # channels [2, 3] become group 1 of the original tensor's axis 1.
    assert torch.equal(out[0, 0, 0], x[0, 0])
    assert torch.equal(out[0, 1, 1], x[0, 3])


# ---------- flatten_temporal ----------

def test_flatten_temporal_shape():
    x = torch.zeros(4, 7, 16)
    flat, _ = ShapeOps.flatten_temporal(x)
    assert flat.shape == (4 * 7, 16)


def test_flatten_temporal_roundtrip_same_features():
    x = torch.randn(3, 5, 8)
    flat, unflatten = ShapeOps.flatten_temporal(x)
    assert torch.equal(unflatten(flat), x)


def test_flatten_temporal_roundtrip_changed_features():
    x = torch.randn(3, 5, 8)
    flat, unflatten = ShapeOps.flatten_temporal(x)
    # Simulate an op that changes the feature dim.
    transformed = flat.sum(dim=-1, keepdim=True)  # (B*T, 1)
    restored = unflatten(transformed)
    assert restored.shape == (3, 5, 1)


def test_flatten_temporal_higher_rank():
    x = torch.randn(2, 3, 4, 5, 6)
    flat, unflatten = ShapeOps.flatten_temporal(x)
    assert flat.shape == (6, 4, 5, 6)
    assert torch.equal(unflatten(flat), x)


def test_flatten_temporal_raises_on_1d():
    x = torch.zeros(10)
    with pytest.raises(ValueError):
        ShapeOps.flatten_temporal(x)
