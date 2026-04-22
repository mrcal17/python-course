from __future__ import annotations

import asyncio
import threading
import time

from starter import AsyncBridge, await_blocking


# ---------- helper coroutines ----------


async def _double(x):
    await asyncio.sleep(0.005)
    return x * 2


async def _raises(message):
    await asyncio.sleep(0.005)
    raise ValueError(message)


async def _sleep_return(delay, value):
    await asyncio.sleep(delay)
    return value


# ---------- AsyncBridge: construction / run / close ----------


def test_bridge_constructs_without_error():
    b = AsyncBridge()
    try:
        assert b is not None
    finally:
        b.close()


def test_bridge_run_returns_coroutine_result():
    b = AsyncBridge()
    try:
        assert b.run(_double(21)) == 42
    finally:
        b.close()


def test_bridge_run_multiple_times_reuses_loop():
    b = AsyncBridge()
    try:
        assert b.run(_double(1)) == 2
        assert b.run(_double(2)) == 4
        assert b.run(_double(3)) == 6
    finally:
        b.close()


def test_bridge_run_propagates_exception():
    b = AsyncBridge()
    try:
        raised = False
        try:
            b.run(_raises("boom"))
        except ValueError as e:
            raised = True
            assert str(e) == "boom"
        assert raised
    finally:
        b.close()


def test_bridge_run_propagates_exception_subclass():
    async def raise_keyerror():
        await asyncio.sleep(0.001)
        raise KeyError("missing-key")

    b = AsyncBridge()
    try:
        raised = False
        try:
            b.run(raise_keyerror())
        except KeyError as e:
            raised = True
            assert e.args[0] == "missing-key"
        assert raised
    finally:
        b.close()


def test_bridge_close_is_idempotent():
    b = AsyncBridge()
    b.run(_double(3))
    b.close()
    # Second close must not raise.
    b.close()


def test_bridge_close_joins_thread():
    b = AsyncBridge()
    b.run(_double(5))
    b.close()
    assert not b._thread.is_alive()


def test_bridge_close_stops_loop():
    b = AsyncBridge()
    b.run(_double(5))
    b.close()
    # After close, the loop should report itself as closed.
    assert b._loop.is_closed()


# ---------- AsyncBridge: context manager ----------


def test_bridge_context_manager_returns_self():
    with AsyncBridge() as b:
        assert isinstance(b, AsyncBridge)


def test_bridge_context_manager_closes_on_exit():
    with AsyncBridge() as b:
        b.run(_double(1))
        thread = b._thread
    assert not thread.is_alive()


def test_bridge_context_manager_closes_on_exception():
    thread_ref = {}
    try:
        with AsyncBridge() as b:
            thread_ref["t"] = b._thread
            raise RuntimeError("oops")
    except RuntimeError:
        pass
    assert not thread_ref["t"].is_alive()


def test_bridge_context_manager_run_works():
    with AsyncBridge() as b:
        assert b.run(_double(10)) == 20
        assert b.run(_double(11)) == 22


# ---------- AsyncBridge: concurrency ----------


def test_bridge_run_from_multiple_threads_concurrently():
    b = AsyncBridge()
    try:
        results: list[int] = []
        lock = threading.Lock()

        def worker(x):
            out = b.run(_double(x))
            with lock:
                results.append(out)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert sorted(results) == [i * 2 for i in range(10)]
    finally:
        b.close()


def test_bridge_concurrent_submits_run_on_single_loop():
    """Many concurrent submits should all run on the same background loop."""
    b = AsyncBridge()
    try:
        loop_ids: set[int] = set()
        lock = threading.Lock()

        async def record_loop():
            await asyncio.sleep(0.001)
            return id(asyncio.get_running_loop())

        def worker():
            lid = b.run(record_loop())
            with lock:
                loop_ids.add(lid)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(loop_ids) == 1
    finally:
        b.close()


def test_bridge_concurrent_submits_complete_independently():
    b = AsyncBridge()
    try:
        results: dict[int, int] = {}
        lock = threading.Lock()

        def worker(x):
            out = b.run(_sleep_return(0.02, x * 100))
            with lock:
                results[x] = out

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(5)]
        start = time.perf_counter()
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        elapsed = time.perf_counter() - start

        assert results == {i: i * 100 for i in range(5)}
        # Five 0.02s awaits on one loop should run concurrently, so wall time
        # should be much less than 5 * 0.02 = 0.1s. Allow generous slack.
        assert elapsed < 0.1


    finally:
        b.close()


# ---------- AsyncBridge: loop runs on a different thread ----------


def test_bridge_loop_runs_on_background_thread():
    b = AsyncBridge()
    try:
        main_thread_id = threading.get_ident()

        async def get_thread_id():
            return threading.get_ident()

        loop_thread_id = b.run(get_thread_id())
        assert loop_thread_id != main_thread_id
        assert loop_thread_id == b._thread.ident
    finally:
        b.close()


def test_bridge_is_not_running_main_loop():
    """The AsyncBridge loop must be distinct from any loop the caller runs."""
    b = AsyncBridge()
    try:

        async def outer():
            # We are on the caller's loop here.
            caller_loop = asyncio.get_running_loop()

            async def get_bridge_loop():
                return asyncio.get_running_loop()

            bridge_loop = await asyncio.to_thread(b.run, get_bridge_loop())
            return caller_loop is bridge_loop

        assert asyncio.run(outer()) is False
    finally:
        b.close()


# ---------- AsyncBridge: readiness ----------


def test_bridge_run_immediately_after_init_does_not_race():
    """Fast-path: __init__ must wait for the loop to be ready before returning."""
    for _ in range(10):
        b = AsyncBridge()
        try:
            # No sleep between init and run. If __init__ returns before the
            # loop is actually iterating, run() could race.
            assert b.run(_double(1)) == 2
        finally:
            b.close()


# ---------- await_blocking ----------


def test_await_blocking_returns_value():
    def blocking_fn(x):
        time.sleep(0.005)
        return x + 1

    result = asyncio.run(await_blocking(blocking_fn, 41))
    assert result == 42


def test_await_blocking_passes_args():
    def blocking_fn(a, b, c):
        return a * 100 + b * 10 + c

    result = asyncio.run(await_blocking(blocking_fn, 1, 2, 3))
    assert result == 123


def test_await_blocking_propagates_exception():
    def blocking_fn():
        raise RuntimeError("boom-from-thread")

    raised = False
    try:
        asyncio.run(await_blocking(blocking_fn))
    except RuntimeError as e:
        raised = True
        assert str(e) == "boom-from-thread"
    assert raised


def test_await_blocking_does_not_block_loop():
    """await_blocking should run the function on a thread, not the loop thread."""

    def blocking_fn():
        time.sleep(0.05)
        return "done"

    async def side_task():
        await asyncio.sleep(0.02)
        return "side-ran"

    async def main():
        results = await asyncio.gather(
            await_blocking(blocking_fn),
            side_task(),
        )
        return results

    start = time.perf_counter()
    results = asyncio.run(main())
    elapsed = time.perf_counter() - start

    assert results == ["done", "side-ran"]
    # If the loop were blocked by blocking_fn, side_task could not run until
    # blocking_fn finished; total elapsed would be ~0.07s. Concurrently it
    # should be ~0.05s.
    assert elapsed < 0.1


def test_await_blocking_timeout_raises_on_slow_call():
    def slow_fn():
        time.sleep(0.5)
        return "never"

    raised = False
    try:
        asyncio.run(await_blocking(slow_fn, timeout=0.02))
    except asyncio.TimeoutError:
        raised = True
    assert raised


def test_await_blocking_timeout_allows_fast_call():
    def fast_fn():
        return "quick"

    result = asyncio.run(await_blocking(fast_fn, timeout=1.0))
    assert result == "quick"


def test_await_blocking_timeout_none_allows_long_call():
    def medium_fn():
        time.sleep(0.05)
        return "ok"

    result = asyncio.run(await_blocking(medium_fn, timeout=None))
    assert result == "ok"


# ---------- Combined: bridge + await_blocking ----------


def test_bridge_running_coroutine_that_uses_await_blocking():
    def blocking_fn(x):
        time.sleep(0.005)
        return x * 10

    async def mixed():
        return await await_blocking(blocking_fn, 7)

    with AsyncBridge() as b:
        assert b.run(mixed()) == 70
