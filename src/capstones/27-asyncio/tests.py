from __future__ import annotations

import asyncio
import time

from starter import AsyncCrawler


# ---------- Mock fetcher helpers ----------


def make_graph_fetch(graph: dict[str, list[str]], delay: float = 0.0):
    """
    Build a mock fetch coroutine that simulates a site whose link graph is
    `graph`: url -> list of outbound urls. The content it returns is the
    list of outbound urls in the `link:<url>` format the crawler expects.
    """

    async def fetch(url: str) -> str:
        if delay:
            await asyncio.sleep(delay)
        if url not in graph:
            raise RuntimeError(f"404 for {url}")
        links = graph[url]
        body_parts = [f"body for {url}"]
        for l in links:
            body_parts.append(f"link:{l}")
        return " ".join(body_parts)

    return fetch


def make_counting_fetch(graph: dict[str, list[str]], delay: float = 0.01):
    """
    Like make_graph_fetch, but also records concurrent-in-flight counts on
    the returned fetch.peak attribute so tests can assert bounded concurrency.
    """
    state = {"in_flight": 0, "peak": 0, "total": 0}

    async def fetch(url: str) -> str:
        state["in_flight"] += 1
        state["peak"] = max(state["peak"], state["in_flight"])
        state["total"] += 1
        try:
            await asyncio.sleep(delay)
            if url not in graph:
                raise RuntimeError(f"404 for {url}")
            body_parts = [f"body for {url}"]
            for l in graph[url]:
                body_parts.append(f"link:{l}")
            return " ".join(body_parts)
        finally:
            state["in_flight"] -= 1

    fetch.state = state  # type: ignore[attr-defined]
    return fetch


def make_flaky_fetch(graph: dict[str, list[str]], fails_for: dict[str, int]):
    """
    `fails_for[url]` = how many times `fetch(url)` raises before succeeding.
    Records attempt counts per URL on fetch.calls.
    """
    calls: dict[str, int] = {}
    remaining = dict(fails_for)

    async def fetch(url: str) -> str:
        calls[url] = calls.get(url, 0) + 1
        if remaining.get(url, 0) > 0:
            remaining[url] -= 1
            raise RuntimeError(f"simulated transient failure for {url}")
        if url not in graph:
            raise RuntimeError(f"404 for {url}")
        body_parts = [f"body for {url}"]
        for l in graph[url]:
            body_parts.append(f"link:{l}")
        return " ".join(body_parts)

    fetch.calls = calls  # type: ignore[attr-defined]
    return fetch


# ---------- Correctness on a known graph ----------


def test_single_seed_no_links():
    graph = {"a": []}
    fetch = make_graph_fetch(graph)
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl(["a"]))
    assert set(result.keys()) == {"a"}
    assert "body for a" in result["a"]


def test_crawls_reachable_urls():
    graph = {
        "a": ["b", "c"],
        "b": ["d"],
        "c": ["d"],
        "d": [],
    }
    fetch = make_graph_fetch(graph)
    crawler = AsyncCrawler(fetch, max_concurrent=4, max_pages=100)
    result = asyncio.run(crawler.crawl(["a"]))
    assert set(result.keys()) == {"a", "b", "c", "d"}


def test_does_not_fetch_unreachable_urls():
    graph = {
        "a": ["b"],
        "b": [],
        "unreachable": ["a"],  # nothing points to "unreachable"
    }
    fetch = make_counting_fetch(graph, delay=0.001)
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl(["a"]))
    assert set(result.keys()) == {"a", "b"}
    assert "unreachable" not in result


def test_deduplicates_repeated_links():
    # b is linked from both a and c, and c links back to a.
    # Each URL should be fetched exactly once.
    graph = {
        "a": ["b", "c"],
        "b": ["a"],
        "c": ["a", "b"],
    }
    fetch = make_counting_fetch(graph, delay=0.001)
    crawler = AsyncCrawler(fetch, max_concurrent=3, max_pages=100)
    result = asyncio.run(crawler.crawl(["a"]))
    assert set(result.keys()) == {"a", "b", "c"}
    # 3 urls, each fetched once
    assert fetch.state["total"] == 3


def test_multiple_seeds():
    graph = {"a": ["x"], "b": ["y"], "x": [], "y": []}
    fetch = make_graph_fetch(graph)
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl(["a", "b"]))
    assert set(result.keys()) == {"a", "b", "x", "y"}


def test_returned_content_matches_fetch():
    graph = {"a": ["b"], "b": []}
    fetch = make_graph_fetch(graph)
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl(["a"]))
    assert result["a"].startswith("body for a")
    assert "link:b" in result["a"]
    assert result["b"] == "body for b"


def test_empty_seed_list():
    graph = {"a": []}
    fetch = make_graph_fetch(graph)
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl([]))
    assert result == {}


# ---------- Bounded concurrency ----------


def test_respects_max_concurrent_is_one():
    graph = {str(i): [] for i in range(6)}
    fetch = make_counting_fetch(graph, delay=0.02)
    crawler = AsyncCrawler(fetch, max_concurrent=1, max_pages=100)
    asyncio.run(crawler.crawl([str(i) for i in range(6)]))
    assert fetch.state["peak"] == 1


def test_respects_max_concurrent_is_three():
    graph = {str(i): [] for i in range(20)}
    fetch = make_counting_fetch(graph, delay=0.02)
    crawler = AsyncCrawler(fetch, max_concurrent=3, max_pages=100)
    asyncio.run(crawler.crawl([str(i) for i in range(20)]))
    assert fetch.state["peak"] <= 3


def test_concurrency_actually_parallel():
    # With max_concurrent=5 and 5 sleeps of 0.05s, total should be ~0.05s,
    # NOT 5 x 0.05 = 0.25s.
    graph = {str(i): [] for i in range(5)}
    fetch = make_counting_fetch(graph, delay=0.05)
    crawler = AsyncCrawler(fetch, max_concurrent=5, max_pages=100)
    start = time.monotonic()
    asyncio.run(crawler.crawl([str(i) for i in range(5)]))
    elapsed = time.monotonic() - start
    assert elapsed < 0.15, f"took {elapsed:.3f}s; 5 parallel fetches should be fast"


def test_concurrency_saturates_to_limit():
    # 10 urls with small delay, limit=4. Peak should actually hit 4
    # (not stay at 1 due to a serialization bug).
    graph = {str(i): [] for i in range(10)}
    fetch = make_counting_fetch(graph, delay=0.03)
    crawler = AsyncCrawler(fetch, max_concurrent=4, max_pages=100)
    asyncio.run(crawler.crawl([str(i) for i in range(10)]))
    assert fetch.state["peak"] == 4


# ---------- max_pages enforcement ----------


def test_max_pages_stops_crawl_on_large_graph():
    # Deep line graph of 100 urls. max_pages=5 should stop early.
    graph = {str(i): [str(i + 1)] for i in range(100)}
    graph["99"] = []
    fetch = make_counting_fetch(graph, delay=0.001)
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=5)
    result = asyncio.run(crawler.crawl(["0"]))
    assert len(result) == 5


def test_max_pages_smaller_than_graph_truncates():
    graph = {str(i): [str(j) for j in range(10) if j != i] for i in range(10)}
    fetch = make_counting_fetch(graph, delay=0.001)
    crawler = AsyncCrawler(fetch, max_concurrent=4, max_pages=3)
    result = asyncio.run(crawler.crawl(["0"]))
    assert len(result) == 3


def test_max_pages_larger_than_graph_fetches_all():
    graph = {"a": ["b"], "b": ["c"], "c": []}
    fetch = make_graph_fetch(graph)
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl(["a"]))
    assert len(result) == 3


def test_max_pages_limits_fetches_issued():
    # With max_pages=3 and a very fanned-out graph, we should not be
    # firing off hundreds of fetches.
    graph = {"root": [f"child{i}" for i in range(200)]}
    for i in range(200):
        graph[f"child{i}"] = []
    fetch = make_counting_fetch(graph, delay=0.001)
    crawler = AsyncCrawler(fetch, max_concurrent=4, max_pages=3)
    asyncio.run(crawler.crawl(["root"]))
    # result has 3, but because of pipelining we allow a few extras.
    # The key thing: not all 201 urls get fetched.
    assert fetch.state["total"] < 50, (
        f"fetched {fetch.state['total']} urls; max_pages=3 should bound this"
    )


# ---------- Retry behavior ----------


def test_retries_transient_failure_once():
    graph = {"a": []}
    # "a" fails once, succeeds on retry.
    fetch = make_flaky_fetch(graph, fails_for={"a": 1})
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl(["a"]))
    assert set(result.keys()) == {"a"}
    assert fetch.calls["a"] == 2  # 1 failure + 1 success


def test_retries_transient_failure_twice():
    graph = {"a": []}
    fetch = make_flaky_fetch(graph, fails_for={"a": 2})
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl(["a"]))
    assert set(result.keys()) == {"a"}
    assert fetch.calls["a"] == 3  # 2 failures + 1 success


def test_gives_up_after_three_failures():
    graph = {"a": [], "b": []}
    # "a" fails forever; "b" succeeds.
    fetch = make_flaky_fetch(graph, fails_for={"a": 99})
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl(["a", "b"]))
    # "a" should be skipped, "b" should succeed.
    assert "a" not in result
    assert "b" in result
    # We tried "a" exactly 3 times total (not 4+).
    assert fetch.calls["a"] == 3


def test_failed_url_does_not_stop_crawl():
    graph = {"a": ["b", "c"], "b": [], "c": []}
    # "b" always fails.
    fetch = make_flaky_fetch(graph, fails_for={"b": 99})
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl(["a"]))
    # "b" missing, others present.
    assert set(result.keys()) == {"a", "c"}


def test_retry_does_not_break_dedup():
    # "a" -> "b", "b" fails once then succeeds. Make sure "b" still only
    # gets recorded once and isn't double-counted as two successful fetches.
    graph = {"a": ["b"], "b": []}
    fetch = make_flaky_fetch(graph, fails_for={"b": 1})
    crawler = AsyncCrawler(fetch, max_concurrent=2, max_pages=100)
    result = asyncio.run(crawler.crawl(["a"]))
    assert set(result.keys()) == {"a", "b"}
    # Exactly 2 attempts for b (1 fail + 1 success), not 4.
    assert fetch.calls["b"] == 2


# ---------- Cancellation cleanup ----------


def test_cancellation_propagates():
    # A slow fetch graph; cancel mid-crawl and make sure CancelledError
    # comes back out of crawl().
    graph = {str(i): [str((i + 1) % 50)] for i in range(50)}
    fetch = make_counting_fetch(graph, delay=0.05)

    async def scenario():
        crawler = AsyncCrawler(fetch, max_concurrent=3, max_pages=1000)
        task = asyncio.create_task(crawler.crawl(["0"]))
        await asyncio.sleep(0.03)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            return "cancelled"
        return "completed"

    outcome = asyncio.run(scenario())
    assert outcome == "cancelled"


def test_cancellation_stops_new_fetches():
    # After a cancellation, no workers should still be issuing fetches.
    graph = {str(i): [str((i + 1) % 200)] for i in range(200)}
    fetch = make_counting_fetch(graph, delay=0.02)

    async def scenario():
        crawler = AsyncCrawler(fetch, max_concurrent=5, max_pages=1000)
        task = asyncio.create_task(crawler.crawl(["0"]))
        await asyncio.sleep(0.05)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        snapshot = fetch.state["total"]
        # Give any (wrongly-)orphaned workers a chance to fire off more fetches.
        await asyncio.sleep(0.1)
        after = fetch.state["total"]
        return snapshot, after

    snapshot, after = asyncio.run(scenario())
    # No fetches should have been issued after the cancel settled.
    assert after == snapshot, (
        f"fetches continued after cancel: {snapshot} -> {after}"
    )


def test_cancellation_no_inflight_after_return():
    graph = {str(i): [str((i + 1) % 100)] for i in range(100)}
    fetch = make_counting_fetch(graph, delay=0.02)

    async def scenario():
        crawler = AsyncCrawler(fetch, max_concurrent=4, max_pages=1000)
        task = asyncio.create_task(crawler.crawl(["0"]))
        await asyncio.sleep(0.05)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        # Everything should have unwound before we get here.
        return fetch.state["in_flight"]

    in_flight = asyncio.run(scenario())
    assert in_flight == 0


# ---------- Interaction ----------


def test_concurrency_and_retry_together():
    graph = {str(i): [] for i in range(8)}
    # Every URL fails once, succeeds on retry.
    fetch = make_flaky_fetch(graph, fails_for={str(i): 1 for i in range(8)})
    crawler = AsyncCrawler(fetch, max_concurrent=4, max_pages=100)
    result = asyncio.run(crawler.crawl([str(i) for i in range(8)]))
    assert len(result) == 8
    for i in range(8):
        assert fetch.calls[str(i)] == 2


def test_large_graph_completes():
    # 100 interconnected urls; should complete in reasonable time.
    n = 100
    graph = {str(i): [str((i + 1) % n), str((i + 2) % n)] for i in range(n)}
    fetch = make_counting_fetch(graph, delay=0.002)
    crawler = AsyncCrawler(fetch, max_concurrent=10, max_pages=1000)
    start = time.monotonic()
    result = asyncio.run(crawler.crawl(["0"]))
    elapsed = time.monotonic() - start
    assert len(result) == n
    # 100 x 0.002 / 10 = 0.02s if perfectly parallel; allow generous slack.
    assert elapsed < 1.0, f"took {elapsed:.2f}s, should be much faster"
