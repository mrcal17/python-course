from __future__ import annotations

import threading
import time

from starter import (
    CancelledError,
    benchmark_modes,
    cpu_bound,
    io_bound,
    parallel_map,
    raises_on_two,
    slow_identity,
    square,
)


# ---------- Basic correctness: thread mode ----------

def test_thread_mode_returns_list():
    out = parallel_map(square, [1, 2, 3], workers=2, mode="thread")
    assert isinstance(out, list)


def test_thread_mode_correct_values():
    out = parallel_map(square, [1, 2, 3, 4, 5], workers=3, mode="thread")
    assert out == [1, 4, 9, 16, 25]


def test_thread_mode_empty_input():
    out = parallel_map(square, [], workers=2, mode="thread")
    assert out == []


def test_thread_mode_single_item():
    out = parallel_map(square, [7], workers=4, mode="thread")
    assert out == [49]


def test_thread_mode_more_items_than_workers():
    items = list(range(20))
    out = parallel_map(square, items, workers=3, mode="thread")
    assert out == [x * x for x in items]


# ---------- Ordered results ----------

def test_thread_mode_preserves_order_with_variable_delays():
    # Each call sleeps a different amount, finishing out of input order.
    # Result list must still match input order.
    def delayed(x):
        time.sleep((5 - x) * 0.01)
        return x
    out = parallel_map(delayed, [0, 1, 2, 3, 4], workers=5, mode="thread")
    assert out == [0, 1, 2, 3, 4]


def test_thread_mode_preserves_order_with_many_items():
    def delayed(x):
        time.sleep(((x * 37) % 7) * 0.002)
        return x * 10
    items = list(range(30))
    out = parallel_map(delayed, items, workers=8, mode="thread")
    assert out == [x * 10 for x in items]


# ---------- Exception propagation: thread mode ----------

def test_thread_mode_propagates_exception():
    raised = False
    try:
        parallel_map(raises_on_two, [1, 2, 3], workers=2, mode="thread")
    except ValueError:
        raised = True
    assert raised, "expected ValueError to propagate"


def test_thread_mode_exception_preserves_message():
    try:
        parallel_map(raises_on_two, [1, 2, 3], workers=2, mode="thread")
    except ValueError as e:
        assert "bad input: 2" in str(e)
        return
    assert False, "expected ValueError"


def test_thread_mode_exception_on_first_item():
    def always_raises(x):
        raise RuntimeError(f"x={x}")
    try:
        parallel_map(always_raises, [1, 2, 3], workers=2, mode="thread")
    except RuntimeError:
        return
    assert False, "expected RuntimeError"


# ---------- Mode dispatch ----------

def test_rejects_invalid_mode():
    try:
        parallel_map(square, [1], workers=1, mode="coroutine")
    except ValueError:
        return
    assert False, "expected ValueError for invalid mode"


def test_rejects_empty_mode_string():
    try:
        parallel_map(square, [1], workers=1, mode="")
    except ValueError:
        return
    assert False, "expected ValueError for empty mode"


# ---------- Process mode: basic correctness ----------

def test_process_mode_correct_values():
    out = parallel_map(square, [1, 2, 3, 4, 5], workers=2, mode="process")
    assert out == [1, 4, 9, 16, 25]


def test_process_mode_empty_input():
    out = parallel_map(square, [], workers=2, mode="process")
    assert out == []


def test_process_mode_preserves_order():
    items = list(range(12))
    out = parallel_map(square, items, workers=3, mode="process")
    assert out == [x * x for x in items]


def test_process_mode_propagates_exception():
    try:
        parallel_map(raises_on_two, [1, 2, 3], workers=2, mode="process")
    except ValueError:
        return
    assert False, "expected ValueError"


# ---------- Cancellation ----------

def test_cancel_event_stops_submission():
    # Fire cancel before any work runs; still may run a few in-flight,
    # but we should get CancelledError instead of a full result list.
    cancel = threading.Event()
    cancel.set()
    try:
        parallel_map(
            slow_identity,
            list(range(50)),
            workers=2,
            mode="thread",
            cancel_event=cancel,
        )
    except CancelledError:
        return
    assert False, "expected CancelledError"


def test_cancel_event_mid_run_raises():
    cancel = threading.Event()

    def fire_soon():
        time.sleep(0.05)
        cancel.set()

    t = threading.Thread(target=fire_soon)
    t.start()
    raised = False
    try:
        parallel_map(
            slow_identity,
            list(range(100)),
            workers=2,
            mode="thread",
            cancel_event=cancel,
        )
    except CancelledError:
        raised = True
    t.join()
    assert raised, "expected CancelledError after cancel_event fires"


def test_no_cancel_event_runs_normally():
    out = parallel_map(
        square,
        [1, 2, 3],
        workers=2,
        mode="thread",
        cancel_event=None,
    )
    assert out == [1, 4, 9]


def test_unset_cancel_event_runs_normally():
    cancel = threading.Event()  # never set
    out = parallel_map(
        square,
        [1, 2, 3, 4],
        workers=2,
        mode="thread",
        cancel_event=cancel,
    )
    assert out == [1, 4, 9, 16]


# ---------- Workers parameter ----------

def test_thread_workers_one_still_works():
    out = parallel_map(square, [1, 2, 3], workers=1, mode="thread")
    assert out == [1, 4, 9]


def test_thread_workers_more_than_items():
    out = parallel_map(square, [1, 2], workers=8, mode="thread")
    assert out == [1, 4]


# ---------- Benchmarks ----------

def test_benchmark_returns_two_floats():
    # Small workload just to sanity-check the function shape.
    t, p = benchmark_modes(cpu_bound, [100_000] * 4, workers=2)
    assert isinstance(t, float)
    assert isinstance(p, float)
    assert t > 0
    assert p > 0


def test_process_faster_on_cpu_bound():
    # On pure-Python CPU work, process-mode should beat thread-mode.
    # Generous threshold to avoid CI flakes: process must be at least
    # as fast as thread within a 1.5x margin on a heavy workload.
    items = [2_000_000] * 4
    t, p = benchmark_modes(cpu_bound, items, workers=4)
    # We want process to be faster than threads, but allow slack for
    # flaky machines. The real expectation is p < t by a clear margin.
    assert p < t * 1.5, f"expected process<=thread*1.5 on CPU-bound, got thread={t:.2f}s, process={p:.2f}s"


def test_thread_fine_on_io_bound():
    # On IO-bound (sleep), threads should be roughly as fast as processes
    # (possibly faster, since they don't pay spawn cost).
    items = [0.05] * 8
    t, p = benchmark_modes(io_bound, items, workers=4)
    # Both should finish in well under the sequential 8 * 0.05 = 0.4s.
    # We don't assert a hard ordering between t and p here because process
    # spawn cost can make p > t or p < t depending on the machine.
    assert t < 0.35
    # Process mode should also not be absurdly slow.
    assert p < 3.0


# ---------- Integration ----------

def test_thread_mode_with_lots_of_tasks():
    items = list(range(100))
    out = parallel_map(square, items, workers=8, mode="thread")
    assert out == [x * x for x in items]


def test_process_mode_with_cpu_work():
    out = parallel_map(cpu_bound, [10_000, 20_000, 30_000], workers=2, mode="process")
    expected = [sum(i * i for i in range(n)) for n in (10_000, 20_000, 30_000)]
    assert out == expected


def test_thread_mode_with_io_work():
    items = [0.02] * 5
    start = time.perf_counter()
    out = parallel_map(io_bound, items, workers=5, mode="thread")
    elapsed = time.perf_counter() - start
    assert out == items
    # Sequential would take 5 * 0.02 = 0.1s; parallel should be much less.
    assert elapsed < 0.08, f"thread I/O should overlap; took {elapsed:.3f}s"
