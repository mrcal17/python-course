from __future__ import annotations

import math

from starter import (
    AddNoise,
    Cache,
    Clip,
    Compose,
    DropKey,
    RandomApply,
    RandomChoice,
    Rename,
    ScalarNormalize,
    Seeded,
)


# ------------------------------------------------------------------
# ScalarNormalize
# ------------------------------------------------------------------

def test_scalar_normalize_center_and_scale():
    n = ScalarNormalize(mean=10.0, std=2.0)
    assert n(12.0) == 1.0


def test_scalar_normalize_zero_mean_unit_std():
    n = ScalarNormalize(mean=0.0, std=1.0)
    assert n(3.0) == 3.0


def test_scalar_normalize_repr_shows_config():
    r = repr(ScalarNormalize(mean=0.5, std=2.0))
    assert "0.5" in r
    assert "2" in r
    assert "ScalarNormalize" in r


# ------------------------------------------------------------------
# Clip
# ------------------------------------------------------------------

def test_clip_above_high():
    c = Clip(low=0.0, high=10.0)
    assert c(100.0) == 10.0


def test_clip_below_low():
    c = Clip(low=0.0, high=10.0)
    assert c(-5.0) == 0.0


def test_clip_in_range_passes_through():
    c = Clip(low=0.0, high=10.0)
    assert c(3.5) == 3.5


# ------------------------------------------------------------------
# AddNoise
# ------------------------------------------------------------------

def test_addnoise_changes_value_with_positive_sigma():
    # With sigma > 0 and a non-zero-producing seed, output != input
    # (probability of drawing exactly 0 from a continuous Gaussian is 0)
    n = AddNoise(sigma=1.0)
    out = n(5.0)
    assert out != 5.0


def test_addnoise_zero_sigma_is_identity():
    n = AddNoise(sigma=0.0)
    assert n(5.0) == 5.0
    assert n(-3.0) == -3.0


# ------------------------------------------------------------------
# DropKey
# ------------------------------------------------------------------

def test_dropkey_p_one_removes_key():
    d = DropKey("b", p=1.0)
    out = d({"a": 1, "b": 2})
    assert "b" not in out
    assert out.get("a") == 1


def test_dropkey_p_zero_keeps_key():
    d = DropKey("b", p=0.0)
    out = d({"a": 1, "b": 2})
    assert out == {"a": 1, "b": 2}


def test_dropkey_does_not_mutate_input():
    d = DropKey("b", p=1.0)
    sample = {"a": 1, "b": 2}
    _ = d(sample)
    assert sample == {"a": 1, "b": 2}


# ------------------------------------------------------------------
# Rename
# ------------------------------------------------------------------

def test_rename_renames_key():
    r = Rename("x", "y")
    out = r({"x": 42, "other": 7})
    assert "x" not in out
    assert out["y"] == 42
    assert out["other"] == 7


def test_rename_missing_key_passes_through():
    r = Rename("x", "y")
    out = r({"a": 1})
    assert out == {"a": 1}


# ------------------------------------------------------------------
# Compose
# ------------------------------------------------------------------

def test_compose_chains_in_order():
    p = Compose(lambda x: x + 1, lambda x: x * 2)
    assert p(3) == 8  # (3+1)*2 = 8


def test_compose_order_matters():
    p1 = Compose(lambda x: x + 1, lambda x: x * 2)
    p2 = Compose(lambda x: x * 2, lambda x: x + 1)
    assert p1(3) != p2(3)


def test_compose_empty_is_identity():
    p = Compose()
    assert p(42) == 42


def test_compose_repr_shows_inner_transforms():
    p = Compose(ScalarNormalize(0.0, 1.0), Clip(-1.0, 1.0))
    r = repr(p)
    assert "ScalarNormalize" in r
    assert "Clip" in r


# ------------------------------------------------------------------
# RandomApply
# ------------------------------------------------------------------

def test_randomapply_p_one_always_applies():
    r = RandomApply(lambda v: v + 100, p=1.0)
    for _ in range(50):
        assert r(5) == 105


def test_randomapply_p_zero_never_applies():
    r = RandomApply(lambda v: v + 100, p=0.0)
    for _ in range(50):
        assert r(5) == 5


def test_randomapply_seeded_is_reproducible():
    # Two Seeded wrappers with the same seed around logically-identical
    # RandomApply transforms should produce the same output on the same input.
    r1 = Seeded(RandomApply(lambda v: v + 100, p=0.5), seed=42)
    r2 = Seeded(RandomApply(lambda v: v + 100, p=0.5), seed=42)
    out1 = [r1(1) for _ in range(20)]
    out2 = [r2(1) for _ in range(20)]
    assert out1 == out2


# ------------------------------------------------------------------
# RandomChoice
# ------------------------------------------------------------------

def test_randomchoice_distribution_matches_weights():
    # With 10000 samples and a 0.7/0.3 split, Chebyshev gives us a very
    # tight bound. The empirical fraction should land within 0.05 of 0.7.
    a = lambda x: "A"
    b = lambda x: "B"
    rc = Seeded(RandomChoice(a, b, p=[0.7, 0.3]), seed=0)
    outs = [rc(None) for _ in range(10000)]
    frac_a = sum(1 for v in outs if v == "A") / 10000
    assert 0.65 <= frac_a <= 0.75


def test_randomchoice_uniform_three_way():
    a = lambda x: "A"
    b = lambda x: "B"
    c = lambda x: "C"
    rc = Seeded(RandomChoice(a, b, c, p=[1 / 3, 1 / 3, 1 / 3]), seed=0)
    outs = [rc(None) for _ in range(10000)]
    frac_a = sum(1 for v in outs if v == "A") / 10000
    frac_b = sum(1 for v in outs if v == "B") / 10000
    frac_c = sum(1 for v in outs if v == "C") / 10000
    # Each should be near 1/3; allow a generous margin
    for f in (frac_a, frac_b, frac_c):
        assert 0.30 <= f <= 0.37
    # And they sum to 1 by construction
    assert math.isclose(frac_a + frac_b + frac_c, 1.0)


def test_randomchoice_weights_not_summing_to_one_raises():
    try:
        RandomChoice(lambda x: x, lambda x: x, p=[0.5, 0.2])
    except ValueError:
        return
    raise AssertionError("expected ValueError for p not summing to 1")


def test_randomchoice_weights_wrong_length_raises():
    try:
        RandomChoice(lambda x: x, lambda x: x, p=[1.0])
    except ValueError:
        return
    raise AssertionError("expected ValueError for len(p) != len(transforms)")


# ------------------------------------------------------------------
# Seeded
# ------------------------------------------------------------------

def test_seeded_same_seed_same_output():
    t1 = Seeded(AddNoise(sigma=1.0), seed=7)
    t2 = Seeded(AddNoise(sigma=1.0), seed=7)
    assert t1(0.0) == t2(0.0)


def test_seeded_different_seed_different_output():
    t1 = Seeded(AddNoise(sigma=1.0), seed=1)
    t2 = Seeded(AddNoise(sigma=1.0), seed=2)
    # Any two continuous Gaussian draws with different seeds are almost
    # surely different values.
    assert t1(0.0) != t2(0.0)


def test_seeded_fresh_instance_replays_sequence():
    # Seeded seeds the wrapped transform at construction time. Two fresh
    # Seeded instances with the same seed replay the same sequence of draws,
    # so calling them N times produces the same N values.
    t1 = Seeded(AddNoise(sigma=1.0), seed=42)
    t2 = Seeded(AddNoise(sigma=1.0), seed=42)
    seq1 = [t1(0.0) for _ in range(5)]
    seq2 = [t2(0.0) for _ in range(5)]
    assert seq1 == seq2
    # And successive draws on the same instance DO vary — the RNG advances
    assert len(set(seq1)) > 1


# ------------------------------------------------------------------
# Cache
# ------------------------------------------------------------------

def test_cache_hit_avoids_recompute():
    calls = [0]

    def expensive(x):
        calls[0] += 1
        return x * x

    c = Cache(expensive, size=4)
    c(3)
    c(3)
    c(3)
    assert calls[0] == 1


def test_cache_multiple_keys():
    calls = [0]

    def expensive(x):
        calls[0] += 1
        return x + 1

    c = Cache(expensive, size=4)
    c(1); c(2); c(3); c(1); c(2); c(3)
    assert calls[0] == 3


def test_cache_returns_correct_values():
    c = Cache(lambda x: x * 10, size=4)
    assert c(5) == 50
    assert c(7) == 70
    assert c(5) == 50  # cached
    assert c(7) == 70  # cached


def test_cache_lru_eviction():
    calls = [0]

    def tracker(x):
        calls[0] += 1
        return x

    c = Cache(tracker, size=2)
    c(1)        # miss; store [1]
    c(2)        # miss; store [1, 2]
    c(1)        # hit; recency [2, 1]
    c(3)        # miss; evict 2 -> store [1, 3]
    assert calls[0] == 3
    c(1)        # hit
    assert calls[0] == 3
    c(2)        # miss again (was evicted)
    assert calls[0] == 4


# ------------------------------------------------------------------
# Integration: full pipeline
# ------------------------------------------------------------------

def test_pipeline_normalize_then_clip():
    pipeline = Compose(
        ScalarNormalize(mean=0.0, std=1.0),
        Clip(low=-1.0, high=1.0),
    )
    assert pipeline(5.0) == 1.0
    assert pipeline(-5.0) == -1.0
    assert pipeline(0.3) == 0.3


def test_pipeline_dict_transforms():
    pipeline = Compose(
        Rename("value", "v"),
        # keep it deterministic for the test
        DropKey("noise", p=1.0),
    )
    out = pipeline({"value": 3, "noise": "x", "keep": True})
    assert out == {"v": 3, "keep": True}


def test_pipeline_seeded_stochastic_is_reproducible():
    build = lambda: Seeded(
        Compose(
            ScalarNormalize(mean=0.0, std=1.0),
            AddNoise(sigma=0.5),
            Clip(low=-10.0, high=10.0),
        ),
        seed=2024,
    )
    p1 = build()
    p2 = build()
    vals = [0.1, -0.3, 4.2, -1.7, 0.0]
    out1 = [p1(v) for v in vals]
    out2 = [p2(v) for v in vals]
    assert out1 == out2
