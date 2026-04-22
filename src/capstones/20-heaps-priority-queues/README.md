# Module 20 Capstone: `EventScheduler`

## Goal

Build an event scheduler — the kind of min-heap-backed priority queue that sits under every discrete-event simulator, timer wheel, and cooperative scheduler you've ever used. Events carry a firing time (`when`), a name, and an optional payload. The scheduler supports enqueueing events at arbitrary times, popping the earliest event, running up to a given time, peeking without removing, and — the interesting part — cancelling events via a predicate, using the classic "lazy invalidation" pattern because `heapq` has no decrease-key / remove-by-value operation.

## Why it matters

This is the data structure beneath almost every simulation and scheduling system you will ever touch. Network simulators, game engines, circuit simulators, operating system schedulers, `asyncio`'s internal timer heap — all of them push timestamped events into a min-heap and pop the one with the earliest time. The challenges are not in the "push" and "pop" (those are one-line heap calls); they are in the surrounding details: tie-breaking by insertion order when two events have the same timestamp, cancelling events without an O(n) scan of the heap, and keeping the "active count" cheap. Every one of those is a real-world engineering concern, and every one has a textbook-standard solution you'll encounter here.

## API

Implement these methods on `EventScheduler`:

- `schedule(when: float, event_name: str, payload=None)` — enqueue an event to fire at time `when`. Events with the same `when` must pop in **insertion order** (FIFO within a timestamp).
- `next_event() -> tuple | None` — pop and return the earliest active event as `(when, event_name, payload)`. Skip cancelled events. Return `None` if there are no active events.
- `run_until(time: float)` — a generator that yields `(when, event_name, payload)` for every active event with `when <= time`, in order. Cancelled events are skipped.
- `cancel(predicate) -> int` — mark every active event matching `predicate(event_name, payload)` as cancelled. Cancelled events remain in the heap but are skipped when popped. Return the number of events newly cancelled. This is **lazy cancellation**: no linear heap scan, no heap mutation.
- `peek() -> tuple | None` — return the earliest active event without removing it. Must skip past cancelled events at the top of the heap (you may remove them while peeking — that's fine, they're cancelled anyway). Return `None` if there are no active events.
- `__len__() -> int` — return the number of active (non-cancelled) events. This must be O(1) — maintain a counter, do not walk the heap.

## Rules

- Python 3.12+.
- Standard library only — `heapq`, `itertools`, etc.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.
- Tie-breaking by insertion order is required, not optional.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner.

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the tuple you push onto the heap</summary>

Two things have to be true: (1) events must sort by `when`, and (2) events with the same `when` must pop in insertion order, without ever comparing the payload (which may be arbitrary / uncomparable).

That means pushing a tuple with at least three things before the payload: the time, a monotonic insertion counter, and a unique event id (or the payload — but the counter alone is enough to ensure uniqueness, which means payloads never need to be compared).

Look up `itertools.count()`.

</details>

<details>
<summary>Hint 2 — lazy cancellation without scanning the heap</summary>

`cancel(predicate)` cannot iterate over the heap looking for matches — that defeats the purpose of a heap. The trick: keep a side structure (a `set` of cancelled event ids, or a `dict[id, bool]`) and add entries to it in `cancel`. On every `next_event` / `peek` / `run_until`, check whether the entry you're about to return is cancelled; if it is, discard it and keep going.

This is why you assign each scheduled event a unique id — you need to be able to mark individual events without ambiguity. (The insertion counter from Hint 1 does double duty here if you never push two events with the same counter.)

</details>

<details>
<summary>Hint 3 — O(1) active count</summary>

You can't compute `len(self._heap) - len(self._cancelled)` cleanly, because the heap may contain events that haven't been popped yet *and* that aren't cancelled. The simplest correct approach: track `self._active_count` manually. Increment in `schedule`, decrement in `cancel` (once per newly cancelled event, not once per call) and also decrement whenever `next_event` / `peek` / `run_until` actually *returns* a live event.

Be careful: `cancel` should only decrement for events that were active before it was called. Cancelling an already-cancelled event is a no-op.

</details>

<details>
<summary>Hint 4 — `peek` that's O(log n) amortised</summary>

If the top of the heap is a cancelled event, `peek` can remove it (because it's dead weight anyway) and look at the next one. Keep peeling off cancelled events until the top is live, then return it without popping. This is the standard "lazy cleanup" idiom: the wasted space from cancelled entries is bounded because every one of them is discarded exactly once, during a peek or pop.

</details>

<details>
<summary>Hint 5 — `run_until` is a generator</summary>

`run_until(time)` yields events as long as the next one has `when <= time` — so it's a natural generator (`def run_until(self, time): ... yield ...`). Loop: peek at the top; if it's gone or its time is > `time`, stop; otherwise pop it (using `next_event`) and yield it. Because `next_event` already handles skipping cancelled entries, your generator stays short.

</details>

## Reference

See the lecture for concept refreshers: `../lecture.mdx`
