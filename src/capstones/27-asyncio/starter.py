from __future__ import annotations

from typing import Awaitable, Callable


class AsyncCrawler:
    """
    Bounded-concurrency async crawler.

    Args:
        fetch: async callable that takes a URL and returns page content (str).
               The returned content may contain outbound link tokens of the form
               "link:<url>" (whitespace-separated); those are the edges your
               crawler should follow.
        max_concurrent: maximum number of simultaneous `fetch` calls.
        max_pages: stop after this many successful fetches.
    """

    def __init__(
        self,
        fetch: Callable[[str], Awaitable[str]],
        max_concurrent: int,
        max_pages: int,
    ) -> None:
        self.fetch = fetch
        self.max_concurrent = max_concurrent
        self.max_pages = max_pages

    async def crawl(self, seed_urls: list[str]) -> dict[str, str]:
        """
        Crawl outward from `seed_urls`, obeying `max_concurrent` and `max_pages`.

        Returns a map of url -> content for every successfully-fetched page.
        Pages that fail all retries are omitted from the result.

        If the caller cancels this coroutine, workers must shut down cleanly
        and `CancelledError` must propagate.
        """
        raise NotImplementedError
