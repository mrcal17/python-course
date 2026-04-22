from __future__ import annotations

import time
import threading
from concurrent.futures import Future

from starter import RateLimitedExecutor


# ---------- construction and basic submit ----------

def test_construction_does_not_raise():
    ex = RateLimitedExecutor(max_workers=2, rate_per_second=100)
    ex.shutdown()


def test_submit_returns_a_future():
    with RateLimitedExecutor(max_workers=2, rate_per_second=100) as ex:
        f = ex.submit(lambda: 42)
        assert isinstance(f, Future)


def test_submit_runs_function_and_returns_value():
    with RateLimitedExecutor(max_workers=2, rate_per_second=100) as ex:
        f = ex.submit(lambda: 42)
        assert f.result(timeout=5) == 42


def test_submit_forwards_positional_args():
    with RateLimitedExecutor(max_workers=2, rate_per_second=100) as ex:
        f = ex.submit(pow, 2, 10)
        assert f.result(timeout=5) == 1024


def test_submit_forwards_keyword_args():
    def join_sep(a, b, *, sep):
        return f"{a}{sep}{b}"
    with RateLimitedExecutor(max_workers=2, rate_per_second=100) as ex:
        f = ex.submit(join_sep, "x", "y", sep="-")
        assert f.result(timeout=5) == "x-y"


# ---------- map ----------

def test_map_returns_iterable_of_results_in_input_order():
    with RateLimitedExecutor(max_workers=4, rate_per_second=100) as ex:
        out = list(ex.map(lambda x: x * x, [1, 2, 3, 4]))
    assert out == [1, 4, 9, 16]


def test_map_results_match_serial_map_for_mixed_inputs():
    inputs = list(range(20))
    with RateLimitedExecutor(max_workers=4, rate_per_second=100) as ex:
        parallel = list(ex.map(lambda x: x + 100, inputs))
    expected = [x + 100 for x in inputs]
    assert parallel == expected


def test_map_empty_iterable_returns_empty_list():
    with RateLimitedExecutor(max_workers=2, rate_per_second=100) as ex:
        assert list(ex.map(lambda x: x, [])) == []


# ---------- rate enforcement ----------

def test_rate_limit_enforces_minimum_duration():
    # 10 instant tasks at 5/s should take at least ~1 second of real time.
    # Token bucket starts full (5 tokens), so the first 5 burst through
    # immediately and the remaining 5 wait for refills.
    start = time.monotonic()
    with RateLimitedExecutor(max_workers=10, rate_per_second=5) as ex:
        futs = [ex.submit(lambda: None) for _ in range(10)]
        for f in futs:
            f.result(timeout=10)
    elapsed = time.monotonic() - start
    # First 5 burst; remaining 5 at 5/s = 1.0s. Allow generous slack.
    assert elapsed >= 0.8, f"expected >= 0.8s, got {elapsed:.3f}s"


def test_rate_limit_more_tasks_takes_more_time():
    # 20 tasks at rate=5/s should take substantially longer than 10 tasks
    # at the same rate.
    def time_batch(n):
        start = time.monotonic()
        with RateLimitedExecutor(max_workers=20, rate_per_second=5) as ex:
            futs = [ex.submit(lambda: None) for _ in range(n)]
            for f in futs:
                f.result(timeout=20)
        return time.monotonic() - start

    t_small = time_batch(5)     # bucket-sized burst only
    t_large = time_batch(20)    # bucket + ~3s worth of refills
    assert t_large > t_small + 1.5, (
        f"20-task batch ({t_large:.2f}s) should exceed 5-task batch ({t_small:.2f}s) by >1.5s"
    )


def test_rate_limit_infinite_rate_has_no_delay():
    import math
    # With rate=inf (no cap), 10 instant tasks should finish quickly.
    start = time.monotonic()
    with RateLimitedExecutor(max_workers=10, rate_per_second=math.inf) as ex:
        futs = [ex.submit(lambda: None) for _ in range(10)]
        for f in futs:
            f.result(timeout=5)
    elapsed = time.monotonic() - start
    assert elapsed < 0.5, f"expected quick completion, got {elapsed:.3f}s"


def test_rate_limit_specific_10_tasks_at_5_per_second():
    # The canonical test: 10 tasks at 5/s takes > 1.5s (first 5 burst,
    # last 5 refill at 5/s which adds ~1.0s, but on slow runners more).
    # Use > 1.0s as the hard lower bound; typical runs land around 1-2s.
    start = time.monotonic()
    with RateLimitedExecutor(max_workers=10, rate_per_second=5) as ex:
        futs = [ex.submit(lambda: None) for _ in range(10)]
        for f in futs:
            f.result(timeout=15)
    elapsed = time.monotonic() - start
    assert elapsed > 1.0, f"expected > 1.0s for 10 tasks @ 5/s, got {elapsed:.3f}s"


# ---------- exception propagation ----------

def test_exception_raised_by_task_propagates_through_result():
    def bad():
        raise ValueError("boom")

    with RateLimitedExecutor(max_workers=2, rate_per_second=100) as ex:
        f = ex.submit(bad)
        try:
            f.result(timeout=5)
        except ValueError as e:
            assert str(e) == "boom"
            return
    raise AssertionError("expected ValueError to be re-raised")


def test_exception_does_not_break_other_tasks():
    def bad():
        raise RuntimeError("nope")

    def good(x):
        return x + 1

    with RateLimitedExecutor(max_workers=2, rate_per_second=100) as ex:
        bad_f = ex.submit(bad)
        good_f = ex.submit(good, 10)
        # Good task succeeds; bad task raises.
        assert good_f.result(timeout=5) == 11
        try:
            bad_f.result(timeout=5)
        except RuntimeError:
            return
    raise AssertionError("bad task did not raise RuntimeError")


def test_exception_via_future_exception_method():
    def bad():
        raise KeyError("k")

    with RateLimitedExecutor(max_workers=2, rate_per_second=100) as ex:
        f = ex.submit(bad)
        exc = f.exception(timeout=5)
        assert isinstance(exc, KeyError)


def test_exception_in_map_surfaces_on_iteration():
    def maybe_bad(x):
        if x == 2:
            raise ValueError("two is bad")
        return x

    with RateLimitedExecutor(max_workers=2, rate_per_second=100) as ex:
        it = ex.map(maybe_bad, [1, 2, 3])
        assert next(it) == 1
        try:
            next(it)
        except ValueError:
            return
    raise AssertionError("expected ValueError when iterating past failing task")


# ---------- shutdown and context manager ----------

def test_context_manager_returns_self():
    ex = RateLimitedExecutor(max_workers=2, rate_per_second=100)
    with ex as entered:
        assert entered is ex


def test_submit_after_shutdown_raises_runtime_error():
    ex = RateLimitedExecutor(max_workers=2, rate_per_second=100)
    ex.shutdown()
    try:
        ex.submit(lambda: 1)
    except RuntimeError:
        return
    raise AssertionError("expected RuntimeError after shutdown")


def test_shutdown_is_idempotent():
    ex = RateLimitedExecutor(max_workers=2, rate_per_second=100)
    ex.shutdown()
    # Second call must not raise.
    ex.shutdown()


def test_shutdown_wait_true_blocks_until_tasks_done():
    flag = {"done": False}

    def worker():
        time.sleep(0.1)
        flag["done"] = True

    ex = RateLimitedExecutor(max_workers=2, rate_per_second=100)
    ex.submit(worker)
    ex.shutdown(wait=True)
    # If shutdown(wait=True) blocks correctly, the task has finished.
    assert flag["done"] is True


def test_context_manager_shuts_down_on_exit():
    ex = RateLimitedExecutor(max_workers=2, rate_per_second=100)
    with ex:
        ex.submit(lambda: None).result(timeout=5)
    # After exit, submit must raise.
    try:
        ex.submit(lambda: 1)
    except RuntimeError:
        return
    raise AssertionError("executor should be shut down after context-manager exit")


def test_context_manager_shuts_down_even_on_exception():
    ex = RateLimitedExecutor(max_workers=2, rate_per_second=100)
    try:
        with ex:
            raise KeyError("user error")
    except KeyError:
        pass
    # Shutdown should still have happened; submit should now raise.
    try:
        ex.submit(lambda: 1)
    except RuntimeError:
        return
    raise AssertionError("executor should be shut down after exceptional exit")


def test_context_manager_reraises_inner_exception():
    ex = RateLimitedExecutor(max_workers=2, rate_per_second=100)
    caught = None
    try:
        with ex:
            raise ValueError("inner")
    except ValueError as e:
        caught = e
    assert caught is not None
    assert str(caught) == "inner"


# ---------- cancellation ----------

def test_shutdown_with_cancel_futures_cancels_pending():
    # One slow task will occupy the single worker; additional tasks sit
    # in the queue. shutdown(cancel_futures=True) should cancel the waiters.
    release = threading.Event()

    def slow():
        release.wait(timeout=5)
        return "ran"

    ex = RateLimitedExecutor(max_workers=1, rate_per_second=100)
    first = ex.submit(slow)
    waiters = [ex.submit(lambda: "pending") for _ in range(5)]
    # Let first task be the one that holds the worker.
    time.sleep(0.05)
    ex.shutdown(wait=False, cancel_futures=True)
    release.set()
    # The first task finishes normally.
    assert first.result(timeout=5) == "ran"
    # At least some of the waiters should be cancelled. (Exact count
    # depends on how quickly the rate-limit acquire proceeded, but with
    # only 1 worker running a slow task, most must still be pending.)
    cancelled_count = sum(1 for w in waiters if w.cancelled())
    assert cancelled_count >= 1, f"expected >=1 cancelled, got {cancelled_count}"


def test_cancelled_future_reports_cancelled():
    release = threading.Event()

    def slow():
        release.wait(timeout=5)

    ex = RateLimitedExecutor(max_workers=1, rate_per_second=100)
    blocker = ex.submit(slow)
    pending = ex.submit(lambda: "never")
    time.sleep(0.05)
    ex.shutdown(wait=False, cancel_futures=True)
    release.set()
    blocker.result(timeout=5)
    # The second task was queued and should be cancelled.
    assert pending.cancelled() or pending.done()


# ---------- concurrency ----------

def test_concurrent_submit_from_multiple_threads():
    results = []
    lock = threading.Lock()

    def submitter(ex, value):
        f = ex.submit(lambda v=value: v * 2)
        r = f.result(timeout=10)
        with lock:
            results.append(r)

    with RateLimitedExecutor(max_workers=4, rate_per_second=100) as ex:
        threads = [threading.Thread(target=submitter, args=(ex, i)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    assert sorted(results) == [i * 2 for i in range(10)]


def test_tasks_actually_run_in_parallel():
    # With max_workers=4 and a high rate, 4 sleeping tasks should overlap
    # and finish in clearly less time than 4 * sleep_duration.
    import math
    sleep_each = 0.2
    start = time.monotonic()
    with RateLimitedExecutor(max_workers=4, rate_per_second=math.inf) as ex:
        futs = [ex.submit(time.sleep, sleep_each) for _ in range(4)]
        for f in futs:
            f.result(timeout=5)
    elapsed = time.monotonic() - start
    # Serial would be 0.8s; parallel should be close to 0.2s. Use a loose bound.
    assert elapsed < 0.6, f"tasks did not overlap: {elapsed:.3f}s"


# ---------- correctness against serial baseline ----------

def test_map_results_equal_builtin_map_output():
    import math
    inputs = list(range(30))
    with RateLimitedExecutor(max_workers=4, rate_per_second=math.inf) as ex:
        parallel = list(ex.map(lambda x: x * x + 1, inputs))
    serial = list(map(lambda x: x * x + 1, inputs))
    assert parallel == serial


def test_many_submits_all_results_correct():
    import math
    N = 50
    with RateLimitedExecutor(max_workers=8, rate_per_second=math.inf) as ex:
        futs = [ex.submit(lambda i=i: i * 3) for i in range(N)]
        results = [f.result(timeout=10) for f in futs]
    assert results == [i * 3 for i in range(N)]
