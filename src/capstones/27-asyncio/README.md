# Module 27 Capstone: `AsyncCrawler`

## Goal

Build a bounded-concurrency, fault-tolerant web crawler on top of `asyncio`. Given a `fetch` coroutine that turns a URL into content, a concurrency ceiling, and a maximum page count, your crawler walks a link graph breadth-first — running up to `max_concurrent` fetches in parallel — and returns `{url: content}` for every page it successfully fetched, until it hits `max_pages`. When the caller cancels the crawl, every worker must shut down cleanly.

## Why it matters

The crawler is a compact test of almost everything in the module: a `Queue` for work items, a `Semaphore` for bounding concurrency, a `TaskGroup` for structured worker supervision, `CancelledError` propagation for clean shutdown, and retry logic layered on top. Swap "fetch a URL" for any bounded-concurrency I/O workload — scraping, batch uploads, queue draining, an index builder — and the skeleton barely changes.

## Specification

Implement `AsyncCrawler` in `starter.py`:

- `AsyncCrawler(fetch, max_concurrent, max_pages)`
  - `fetch: Callable[[str], Awaitable[str]]` — an injected coroutine. Given a URL, it returns the page's content as a string. The tests pass in mock fetchers that simulate a link graph and controlled failures. Content may contain outbound URLs in the form `link:<url>` substrings — that's how your crawler discovers more work.
  - `max_concurrent: int` — the maximum number of concurrent `fetch` calls in flight at any moment.
  - `max_pages: int` — stop after this many pages have been *successfully* fetched.
- `async def crawl(self, seed_urls: list[str]) -> dict[str, str]`
  - Starts the crawl from the given seed URLs.
  - Returns a dict mapping every successfully-fetched URL to its content.
  - Must respect `max_concurrent` and `max_pages`.
  - On cancellation, must shut down every worker cleanly and propagate the `CancelledError`.

### Required behaviours

- **Concurrency.** At most `max_concurrent` `fetch` calls may be in flight at any instant. Enforce with `asyncio.Semaphore`.
- **Work distribution.** Use an `asyncio.Queue[str]` of pending URLs. Workers consume from the queue; link discovery during `fetch` puts new URLs back on it.
- **Dedup.** Every URL is fetched at most once. Track a set of URLs you've already seen and don't re-enqueue duplicates.
- **Retry.** If `fetch(url)` raises, retry up to 3 attempts total. After the third failure, skip the URL silently (do not include it in the result dict). Retries do *not* count against `max_concurrent` beyond the slot they already hold.
- **max_pages.** Stop fetching once the result dict contains `max_pages` entries. In-flight fetches can be allowed to complete, but no new fetches should start after the limit is reached.
- **Graceful cancellation.** If the caller cancels `crawl`, every worker stops at its next `await`, the crawler tears down cleanly, and `CancelledError` propagates to the caller. No tasks are left orphaned on the loop. (Run your crawler inside a `TaskGroup` and re-raise `CancelledError` appropriately.)
- **Link extraction.** URLs discovered inside fetched content are identified by the token form `link:<url>` — that is, the substring `link:` followed by non-whitespace characters until the next whitespace or end of string. This is a simplification so you don't need an HTML parser; it models what a real crawler would do.

### What to build on (the tools)

- `asyncio.Queue` for the pending-URL buffer.
- `asyncio.Semaphore(max_concurrent)` for the concurrency cap.
- `asyncio.TaskGroup` for worker supervision.
- `asyncio.CancelledError` handling for graceful shutdown.

## Rules

- Python 3.12+.
- Standard library only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run through the course runner (it discovers top-level `def test_*` functions in `tests.py` and wraps async scenarios with `asyncio.run`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — overall architecture</summary>

One queue. `N` worker coroutines, each in a loop: `url = await queue.get()`; under a semaphore, `content = await fetch_with_retry(url)`; scan `content` for new URLs, enqueue unseen ones; record `results[url] = content`. Bail out of the worker loop when `len(results) >= max_pages` or the queue is empty and no other worker is actively fetching. The tricky part is knowing when to stop.

</details>

<details>
<summary>Hint 2 — termination</summary>

Two sensible termination strategies:

- **Sentinel-based.** Pre-decide the max work; push `None` onto the queue `N` times (one per worker) when you're done, and have workers exit on `None`.
- **Counter-based.** Track "active fetches"; when the queue is empty AND no worker is currently fetching, the crawl is done. This is more robust if link discovery can enqueue more work mid-crawl.

For a bounded `max_pages`, the cleanest form is: have workers check a shared "stop" condition each iteration and exit. A `asyncio.Event` you `set()` when `len(results) >= max_pages` is clean; every worker checks the event at the top of its loop.

</details>

<details>
<summary>Hint 3 — cancellation propagation</summary>

If you wrap your workers in `asyncio.TaskGroup`, a `CancelledError` raised into `crawl` will cancel every worker, and the `async with` exit will wait for each to unwind before re-raising. Inside a worker, `try`/`except asyncio.CancelledError: raise` around any setup/cleanup you do — don't swallow it. If you `try` around `fetch` to handle failures, make sure your handler only catches `Exception`, not `BaseException`, so `CancelledError` passes through.

</details>

<details>
<summary>Hint 4 — retry logic</summary>

A small helper coroutine:

```python
async def _fetch_with_retry(self, url):
    for attempt in range(3):
        try:
            return await self.fetch(url)
        except asyncio.CancelledError:
            raise
        except Exception:
            if attempt == 2:
                return None  # give up
```

Return `None` on final failure; let the worker treat `None` as "skip this URL." Don't let `Exception` bleed out of the worker, but *do* let `CancelledError` bleed out so cancellation still works.

</details>

<details>
<summary>Hint 5 — link extraction</summary>

A cheap regex works: `re.findall(r"link:(\S+)", content)` extracts everything after `link:` up to the next whitespace. That's the entire "HTML parser" for this exercise.

</details>

## Reference

See the module sections for concept refreshers: `../../content/modules/27-asyncio/sections/`
