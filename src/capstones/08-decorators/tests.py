from __future__ import annotations

import time

from starter import timed, retry, cached_with_expiry


# ---------- @timed ----------

def test_timed_records_one_call():
    timed.stats.clear()

    @timed()
    def work():
        return 42

    assert work() == 42
    assert len(timed.stats["work"]) == 1
    assert timed.stats["work"][0] >= 0


def test_timed_records_multiple_calls():
    timed.stats.clear()

    @timed()
    def work():
        return None

    work()
    work()
    work()
    assert len(timed.stats["work"]) == 3


def test_timed_uses_label_when_given():
    timed.stats.clear()

    @timed(label="custom_key")
    def work():
        return 1

    work()
    assert "custom_key" in timed.stats
    assert "work" not in timed.stats


def test_timed_duration_is_nonnegative_and_reasonable():
    timed.stats.clear()

    @timed()
    def work():
        time.sleep(0.01)

    work()
    duration = timed.stats["work"][0]
    # At least the sleep, allow generous upper bound for CI jitter.
    assert duration >= 0.005
    assert duration < 5.0


def test_timed_preserves_name():
    @timed()
    def greet():
        """Say hi."""
        return "hi"

    assert greet.__name__ == "greet"


def test_timed_preserves_docstring():
    @timed()
    def greet():
        """Say hi."""
        return "hi"

    assert greet.__doc__ == "Say hi."


def test_timed_returns_value_unchanged():
    @timed()
    def compute(x, y):
        return x * y

    assert compute(6, 7) == 42


# ---------- @retry ----------

def test_retry_succeeds_first_try_calls_once():
    calls = [0]

    @retry(max_attempts=3)
    def work():
        calls[0] += 1
        return "ok"

    assert work() == "ok"
    assert calls[0] == 1


def test_retry_eventually_succeeds():
    calls = [0]

    @retry(max_attempts=3, exceptions=(ValueError,))
    def work():
        calls[0] += 1
        if calls[0] < 3:
            raise ValueError("fail")
        return "ok"

    assert work() == "ok"
    assert calls[0] == 3


def test_retry_exceeds_attempts_raises_last_exception():
    calls = [0]

    @retry(max_attempts=3, exceptions=(ValueError,))
    def work():
        calls[0] += 1
        raise ValueError(f"fail-{calls[0]}")

    try:
        work()
    except ValueError as e:
        # Must be the *last* exception, not the first.
        assert str(e) == "fail-3"
    else:
        assert False, "expected ValueError"
    assert calls[0] == 3


def test_retry_does_not_catch_unlisted_exceptions():
    calls = [0]

    @retry(max_attempts=3, exceptions=(ValueError,))
    def work():
        calls[0] += 1
        raise TypeError("not retried")

    try:
        work()
    except TypeError:
        pass
    else:
        assert False, "expected TypeError to propagate"
    # Should only have been attempted once — TypeError is not in the list.
    assert calls[0] == 1


def test_retry_with_multiple_exception_types():
    calls = [0]

    @retry(max_attempts=5, exceptions=(ValueError, KeyError))
    def work():
        calls[0] += 1
        if calls[0] == 1:
            raise ValueError("a")
        if calls[0] == 2:
            raise KeyError("b")
        return "ok"

    assert work() == "ok"
    assert calls[0] == 3


def test_retry_backoff_sleeps_between_attempts():
    calls = [0]

    @retry(max_attempts=3, exceptions=(ValueError,), backoff=0.05)
    def work():
        calls[0] += 1
        raise ValueError("always")

    start = time.perf_counter()
    try:
        work()
    except ValueError:
        pass
    elapsed = time.perf_counter() - start
    # 3 attempts means 2 sleeps of 0.05 between them = at least ~0.1s.
    assert elapsed >= 0.08


def test_retry_preserves_name():
    @retry(max_attempts=2)
    def greet():
        """Say hi."""
        return "hi"

    assert greet.__name__ == "greet"


def test_retry_preserves_docstring():
    @retry(max_attempts=2)
    def greet():
        """Say hi."""
        return "hi"

    assert greet.__doc__ == "Say hi."


# ---------- @cached_with_expiry ----------

def test_cache_returns_correct_value():
    @cached_with_expiry(seconds=10)
    def double(x):
        return x * 2

    assert double(3) == 6
    assert double(5) == 10


def test_cache_hit_skips_body():
    calls = [0]

    @cached_with_expiry(seconds=10)
    def compute(x):
        calls[0] += 1
        return x * 2

    compute(4)
    compute(4)
    compute(4)
    assert calls[0] == 1


def test_cache_distinguishes_different_args():
    calls = [0]

    @cached_with_expiry(seconds=10)
    def compute(x):
        calls[0] += 1
        return x * 2

    compute(1)
    compute(2)
    compute(3)
    compute(1)
    assert calls[0] == 3


def test_cache_expires_after_ttl():
    calls = [0]

    @cached_with_expiry(seconds=0.05)
    def compute(x):
        calls[0] += 1
        return x * 2

    compute(7)
    assert calls[0] == 1
    compute(7)  # cache hit
    assert calls[0] == 1
    time.sleep(0.1)  # past TTL
    compute(7)  # recomputed
    assert calls[0] == 2


def test_cache_kwargs_are_cached():
    calls = [0]

    @cached_with_expiry(seconds=10)
    def compute(x, y=0):
        calls[0] += 1
        return x + y

    compute(1, y=2)
    compute(1, y=2)
    assert calls[0] == 1
    assert compute(1, y=2) == 3


def test_cache_unhashable_arg_raises_or_falls_back():
    @cached_with_expiry(seconds=10)
    def compute(x):
        return sum(x)

    # Either raise TypeError (strict mode) or fall through and just compute.
    # Both are acceptable implementations; the test accepts both.
    try:
        result = compute([1, 2, 3])
    except TypeError:
        # Strict mode: fine.
        return
    # Fall-through mode: the call must still compute the right answer.
    assert result == 6


def test_cache_preserves_name():
    @cached_with_expiry(seconds=10)
    def greet(name):
        """Say hi."""
        return f"hi {name}"

    assert greet.__name__ == "greet"


def test_cache_preserves_docstring():
    @cached_with_expiry(seconds=10)
    def greet(name):
        """Say hi."""
        return f"hi {name}"

    assert greet.__doc__ == "Say hi."


# ---------- Stacking combinations (pairs) ----------

def test_stack_timed_over_retry():
    timed.stats.clear()
    calls = [0]

    @timed()
    @retry(max_attempts=3, exceptions=(ValueError,))
    def work():
        calls[0] += 1
        if calls[0] < 2:
            raise ValueError("once")
        return "ok"

    assert work() == "ok"
    # Timed records one outer call even though retry attempted twice inside.
    assert len(timed.stats["work"]) == 1
    assert calls[0] == 2


def test_stack_timed_over_cache_hits_are_fast_and_recorded():
    timed.stats.clear()

    @timed()
    @cached_with_expiry(seconds=10)
    def compute(x):
        return x * 2

    compute(4)
    compute(4)  # cache hit; still timed
    assert len(timed.stats["compute"]) == 2


def test_stack_retry_over_cache_only_computes_once_on_repeat():
    calls = [0]

    @retry(max_attempts=3, exceptions=(ValueError,))
    @cached_with_expiry(seconds=10)
    def compute(x):
        calls[0] += 1
        return x * 2

    compute(5)
    compute(5)
    assert calls[0] == 1


# ---------- Integration: all three stacked ----------

def test_stack_all_three():
    timed.stats.clear()
    calls = [0]

    @timed(label="flaky_compute")
    @retry(max_attempts=5, exceptions=(ValueError,))
    @cached_with_expiry(seconds=10)
    def flaky_compute(x):
        calls[0] += 1
        if calls[0] < 3:
            raise ValueError("still warming up")
        return x * x

    # First call: raises twice (retry catches), succeeds third attempt,
    # then caches 7 -> 49.
    assert flaky_compute(7) == 49
    assert calls[0] == 3

    # Second call with same arg: cache hit, no new body calls.
    assert flaky_compute(7) == 49
    assert calls[0] == 3

    # Timed recorded both outer calls.
    assert len(timed.stats["flaky_compute"]) == 2


def test_stack_all_three_preserves_name():
    @timed()
    @retry(max_attempts=2)
    @cached_with_expiry(seconds=10)
    def flaky_compute(x):
        """A computation."""
        return x

    assert flaky_compute.__name__ == "flaky_compute"
    assert flaky_compute.__doc__ == "A computation."
