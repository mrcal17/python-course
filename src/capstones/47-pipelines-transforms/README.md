# Module 47 Capstone: A Stdlib-Only Data Pipeline

## Goal

Build a small, composable data-pipeline library — the shape of `torchvision.transforms.v2` but with zero external dependencies. By the end, you will have implemented:

- Composition primitives: `Compose`, `RandomChoice`, `RandomApply`, `Seeded`, `Cache`.
- Scalar transforms: `ScalarNormalize`, `Clip`, `AddNoise`.
- Dict transforms: `DropKey`, `Rename`.

The point is to see the entire abstraction in under 200 lines of Python — no torch, no numpy, no optional-dependency juggling. Every concept from the module (callable-as-transform, ordering, stochastic transforms, seeding, caching) appears in the code you write.

## Why it matters

Once you have written the pipeline abstraction yourself, you never again have to guess what `T.Compose` is doing under the hood — it's the four-line `for t in self.transforms: sample = t(sample)` you wrote in `Compose.__call__`. The same is true for every other primitive. `torchvision.transforms.v2` adds tensor plumbing, `datasets.map` adds parallelism, `tf.data.Dataset` adds graph compilation — but the kernel of each is the callable-chain you will have built here. Reproducibility matters the most: when you later debug a training run that diverges between Tuesday and Wednesday, you will remember that your `Seeded` wrapper replaced `rng` in place at construction time and you will know exactly what knobs to check in the real library.

## Required API

Implement the classes in `starter.py`. Public names and signatures are fixed; you may add helpers and `_private` methods as you like.

### Composition primitives

- `Compose(*transforms)` — store the transforms in order; calling it threads the sample through each in turn. `Compose(t1, t2, t3)(x)` is `t3(t2(t1(x)))`.
- `RandomChoice(*transforms, p: list[float])` — pick one transform per call, weighted by `p`. Weights must be non-negative and sum to 1.0 (within a tiny tolerance); raise `ValueError` otherwise. Raise `ValueError` if `len(p) != len(transforms)`.
- `RandomApply(transform, p: float)` — apply `transform` with probability `p`, otherwise pass the sample through unchanged.
- `Seeded(transform, seed: int)` — at construction, seeds every stochastic descendant of `transform`. Two `Seeded` instances with the same seed around the same transform shape will replay the same draw sequence. See the starter file for the seeding convention (`rng` attribute, `.transforms`/`.transform` recursion).
- `Cache(transform, size: int)` — an LRU cache keyed by input. On hit, return the cached output without calling `transform`. On miss, call, store, evict the least-recently-used entry if the cache is full.

### Scalar transforms

- `ScalarNormalize(mean, std)` — `(x - mean) / std`.
- `Clip(low, high)` — `max(low, min(high, x))`.
- `AddNoise(sigma)` — `x + N(0, sigma)` using `random.gauss`, from a per-instance `random.Random` called `self.rng`. When `sigma == 0` return `x` unchanged.

### Dict transforms

- `DropKey(key, p)` — with probability `p`, drop `key` from the sample dict; otherwise pass through. Uses `self.rng`. Must not mutate the input dict (return a fresh copy).
- `Rename(from_key, to_key)` — rename `from_key` to `to_key`. If `from_key` is absent, pass the sample through unchanged. If `to_key` already exists, overwrite. Must not mutate the input dict.

### `__repr__` on every stateful transform

Every class that stores config must return a readable `__repr__` showing that config — e.g. `ScalarNormalize(mean=0.5, std=2.0)`, `Compose(ScalarNormalize(...), Clip(...))`. The tests check a couple of these; you should give *all* of them good reprs because it's the cheapest debugging aid in the library.

## Rules

- Python 3.12+.
- Standard library only (no torch, no numpy, no third-party packages).
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run through the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the `rng` convention</summary>

Every stochastic transform creates a `self.rng = random.Random()` in `__init__` and draws from it (`self.rng.random()`, `self.rng.gauss(0, sigma)`) instead of using the `random` module's global state. Two reasons:

1. Two transforms in the same pipeline don't step on each other's state.
2. `Seeded` can reset one transform's RNG without affecting any other code that happens to be using `random`.

</details>

<details>
<summary>Hint 2 — how `Seeded` actually seeds a nested tree</summary>

`Seeded` needs to walk the transform tree and replace every stochastic descendant's `rng` with a fresh `random.Random(seed)`. A tree walk that handles the three cases (leaf with `rng`, composite with `.transforms` list, composite with `.transform` singleton) in one pass is all you need. Use distinct sub-seeds for children so each stochastic node has independent state — e.g. `seed + i * 1_000_003` for the i-th child — otherwise all your stochastic transforms share one RNG sequence, which is surprising and usually wrong.

Implement `Seeded.__init__` to call this walker once. `__call__` then does nothing but dispatch to the wrapped transform.

</details>

<details>
<summary>Hint 3 — `RandomChoice` without `random.choices`</summary>

You *can* use `random.choices(..., weights=p, k=1)[0]`, but it reads from `random`'s global state, which doesn't play nicely with `Seeded`. The tiny weighted-draw loop is six lines:

```python
r = self.rng.random()          # uniform in [0, 1)
acc = 0.0
for w, t in zip(self.p, self.transforms):
    acc += w
    if r < acc:
        return t(sample)
return self.transforms[-1](sample)   # floating-point safety net
```

</details>

<details>
<summary>Hint 4 — the LRU cache bookkeeping</summary>

You need two structures: a dict (`key -> value`) for O(1) lookup, and a list of keys ordered by recency (least-recently-used at the front, most-recently-used at the end). On hit, `remove` the key and `append` it (bumps to the end). On miss, if the cache is full, pop the first element of the list and delete it from the dict; then append the new key and store the value.

Yes, `list.remove` is O(N). For a real LRU you'd use `collections.OrderedDict` with `move_to_end`, or a doubly-linked list. For the tests here, the list approach is fine and keeps the code readable.

</details>

<details>
<summary>Hint 5 — why `DropKey`/`Rename` must not mutate the input</summary>

Because they're transforms in a pipeline that reuses the same source sample many times (the same dict might flow through the pipeline once per epoch). If you mutate the input, the second epoch sees a sample that's already been processed, and everything downstream breaks in hard-to-debug ways. The habit is: **transforms return a new value, never modify the input in place.** `dict(sample)` is the cheap one-liner.

</details>

## Reference

See the module sections for concept refreshers: `../../content/modules/47-pipelines-transforms/`.
