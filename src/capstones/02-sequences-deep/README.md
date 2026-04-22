# Module 2 Capstone: `RingBuffer`

## Goal

Build a bounded FIFO container — a ring buffer — that acts like a sequence. `RingBuffer(capacity=3)` holds at most three items; once full, the next push at either end silently overwrites the element at the opposite end. Your buffer will work with `len`, indexing (positive and negative), iteration, `for` loops, `list(...)`, `sum(...)`, `in`, and will round-trip through `repr`. All of that is driven by a handful of well-chosen dunders plus an internal storage strategy — the same design leverage Module 1 earned with `FrenchDeck`.

## Why it matters

`collections.deque(maxlen=N)` already exists, so why build one? Two reasons. First, the ring buffer is the classic worked example for circular storage: modular index arithmetic, two-pointer head/tail layout, and the classic question of whether `head == tail` means empty or full. Second, it's a *custom sequence*: you implement `__len__`, `__getitem__`, `__iter__`, and `__repr__` by hand instead of delegating to a built-in list. When you're done, the reason `list(rb)`, `sum(rb)`, and `x in rb` all Just Work is something you can explain from the inside.

## The shape

```
capacity = 4
initial:      [ _ , _ , _ , _ ]    head=0 size=0
push_back(1): [ 1 , _ , _ , _ ]    head=0 size=1
push_back(2): [ 1 , 2 , _ , _ ]    head=0 size=2
push_back(3): [ 1 , 2 , 3 , _ ]    head=0 size=3
push_back(4): [ 1 , 2 , 3 , 4 ]    head=0 size=4
push_back(5): [ 5 , 2 , 3 , 4 ]    head=1 size=4   (full, oldest overwritten)
list(rb)   -> [2, 3, 4, 5]                          (logical order, not storage)
```

The key invariant: the buffer has a *logical* order (oldest-to-newest) that may or may not match its *storage* order. `__getitem__` translates a logical index to a physical slot — typically `(head + i) % capacity`.

## Required methods

- `__init__(capacity)` — raise `ValueError` if capacity is not a positive integer.
- `push_back(item)` — add at the newest end; when full, overwrite the oldest.
- `push_front(item)` — add at the oldest end; when full, overwrite the newest.
- `pop_back()` / `pop_front()` — remove from the newest / oldest end; `IndexError` on empty.
- `__len__()` — items currently held.
- `__getitem__(i)` — logical indexing, oldest at 0, newest at `len(self) - 1`. Support negative indices. `IndexError` for out-of-range. No slicing required.
- `__iter__()` — yield in logical order, oldest to newest. A generator is fine.
- `__repr__()` — eval-roundtrippable. See `test_repr_roundtrips` for the expected shape.
- `from_items(capacity, items)` — classmethod; a helper `__repr__` can call into.

Truthiness (`bool(rb)`) comes from `__len__` automatically — empty is falsy, non-empty is truthy.

## Rules

- Python 3.12+.
- Standard library only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.
- Internal storage should be a fixed-size list of length `capacity` plus head and size indices — not a live list you `append`/`pop` into. Practicing the arithmetic is the point.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — empty vs full</summary>

With only `head` and `tail`, `head == tail` is ambiguous. Two fixes: track a separate `size` integer, or leave one slot always unused. Option (a) is clearer here.

</details>

<details>
<summary>Hint 2 — logical-to-physical index</summary>

Let `head` be the physical index of the *oldest* element. Then logical index `i` maps to physical `(head + i) % capacity`. For negative logical indices, first convert: if `i < 0`, treat it as `i + size`. Bounds-check against `size`, not `capacity`.

</details>

<details>
<summary>Hint 3 — push_back on a full buffer</summary>

Write at `(head + size) % capacity`. If `size == capacity`, also advance `head = (head + 1) % capacity` (evicting the oldest) and leave `size` at capacity. Otherwise, increment `size`.

</details>

<details>
<summary>Hint 4 — eval-roundtrippable repr</summary>

One format: `RingBuffer.from_items(capacity=4, items=[2, 3, 4, 5])`. Define a classmethod `from_items(cls, capacity, items)` that builds a fresh buffer and pushes each item. Your `__repr__` emits that literal call. The test suite does `eval(repr(rb), {"RingBuffer": RingBuffer})`.

</details>

## Reference

See the module sections for concept refreshers, especially section 7 on `collections.deque` (this capstone's spiritual predecessor) and section 1's flat-vs-container distinction.
