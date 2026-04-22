"""
Module 47 Capstone: A Stdlib-Only Data Pipeline

Build a composable transform pipeline library. No torch, no numpy, no third-party
dependencies — pure stdlib so the whole thing is testable anywhere.

Public API you must implement:

    Compose(*transforms)             -- chain transforms in order
    RandomChoice(*transforms, p=...) -- pick one transform per call, weighted
    RandomApply(transform, p)        -- apply with probability p
    Seeded(transform, seed)          -- wrap a stochastic transform w/ a fixed seed
    Cache(transform, size)           -- LRU-cache transform outputs

    ScalarNormalize(mean, std)       -- (x - mean) / std
    Clip(low, high)                  -- max(low, min(high, x))
    AddNoise(sigma)                  -- x + N(0, sigma)  -- stochastic
    DropKey(key, p)                  -- drop a dict key with probability p
    Rename(from_key, to_key)         -- rename a dict key

Every stateful transform should have a sensible __repr__ showing its config —
this is how pipelines become debuggable at a glance.

Scalar transforms operate on numbers (int/float). DropKey and Rename operate
on dicts. Compose, RandomChoice, RandomApply are generic — they assume their
inner transforms handle the sample type correctly.

Notes:
- Stochastic transforms (RandomChoice, RandomApply, AddNoise, DropKey) must
  use a per-instance `random.Random` if you want Seeded to work.
- Cache keys MUST be hashable. If a caller tries to cache a transform that
  returns unhashable outputs, that's fine; only the INPUT has to be hashable
  to serve as a key.

Run the tests:
    python -m pytest tests.py -v
"""
from __future__ import annotations

import random
from typing import Any, Callable


# ------------------------------------------------------------------
# Composition primitives
# ------------------------------------------------------------------

class Compose:
    """Chain transforms: Compose(t1, t2, t3)(x) is t3(t2(t1(x)))."""

    def __init__(self, *transforms: Callable[[Any], Any]) -> None:
        raise NotImplementedError

    def __call__(self, sample: Any) -> Any:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


class RandomChoice:
    """Pick one of the given transforms per call, weighted by `p`.

    `p` must be a sequence of non-negative floats that sum to 1.0 (within
    a small tolerance). If the weights don't sum to 1, raise ValueError.
    """

    def __init__(self, *transforms: Callable[[Any], Any], p: list[float]) -> None:
        raise NotImplementedError

    def __call__(self, sample: Any) -> Any:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


class RandomApply:
    """Apply `transform` with probability `p`, otherwise pass through."""

    def __init__(self, transform: Callable[[Any], Any], p: float) -> None:
        raise NotImplementedError

    def __call__(self, sample: Any) -> Any:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


class Seeded:
    """Wrap a stochastic transform with a fixed seed.

    At CONSTRUCTION time, seeds the wrapped transform (and any stochastic
    descendants, if it's a composite like Compose) using `seed`. After that,
    the wrapped transform runs on its own — `__call__` just dispatches to it.

    Two fresh `Seeded` instances with the same seed around the same transform
    shape will replay the same sequence of draws, so calling each N times
    produces the same N outputs. This is the reproducibility guarantee that
    makes pipelines comparable across runs.

    Convention: every stochastic transform in this mini-framework exposes an
    attribute `rng: random.Random`. Seeded replaces that attribute. Composite
    transforms expose either `.transforms` (list, as in Compose / RandomChoice)
    or `.transform` (single, as in RandomApply, Cache), which Seeded recurses
    into. Seeded does not need to know what the transform actually does.
    """

    def __init__(self, transform: Any, seed: int) -> None:
        raise NotImplementedError

    def __call__(self, sample: Any) -> Any:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


class Cache:
    """LRU-cache the outputs of `transform` by input.

    `size` is the maximum cache size. Inputs must be hashable to serve as
    keys. On hit, returns the cached output without calling `transform`.
    On miss, calls `transform`, stores the result, and evicts the least
    recently used entry if the cache is at capacity.
    """

    def __init__(self, transform: Callable[[Any], Any], size: int) -> None:
        raise NotImplementedError

    def __call__(self, sample: Any) -> Any:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


# ------------------------------------------------------------------
# Scalar transforms
# ------------------------------------------------------------------

class ScalarNormalize:
    """(x - mean) / std."""

    def __init__(self, mean: float, std: float) -> None:
        raise NotImplementedError

    def __call__(self, x: float) -> float:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


class Clip:
    """max(low, min(high, x))."""

    def __init__(self, low: float, high: float) -> None:
        raise NotImplementedError

    def __call__(self, x: float) -> float:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


class AddNoise:
    """x + Gaussian(0, sigma). Stochastic; uses self.rng so Seeded works."""

    def __init__(self, sigma: float) -> None:
        raise NotImplementedError

    def __call__(self, x: float) -> float:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


# ------------------------------------------------------------------
# Dict transforms
# ------------------------------------------------------------------

class DropKey:
    """Drop `key` from the sample dict with probability `p`. Uses self.rng."""

    def __init__(self, key: str, p: float) -> None:
        raise NotImplementedError

    def __call__(self, sample: dict) -> dict:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError


class Rename:
    """Rename `from_key` to `to_key` in the sample dict.

    If `from_key` is absent, pass the sample through unchanged. If `to_key`
    already exists, overwrite it (this is the simplest behavior and the
    tests rely on it).
    """

    def __init__(self, from_key: str, to_key: str) -> None:
        raise NotImplementedError

    def __call__(self, sample: dict) -> dict:
        raise NotImplementedError

    def __repr__(self) -> str:
        raise NotImplementedError
