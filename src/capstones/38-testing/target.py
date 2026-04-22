"""
A tiny URL-handling library with no tests.

Six public functions (plus one private helper). Your job is to write a
comprehensive pytest suite in `tests.py` that exercises all of them,
using every technique from Module 38: example-based tests, parametrize,
fixtures, mocks, and at least one Hypothesis property.

Do NOT modify this file. Treat it as a black box with a known API.
"""

from __future__ import annotations

import re
import urllib.request
from dataclasses import dataclass


@dataclass(frozen=True)
class URL:
    scheme: str
    host: str
    port: int | None
    path: str
    query: dict[str, str]


_URL_RE = re.compile(
    r"^(?P<scheme>[a-zA-Z][a-zA-Z0-9+\-.]*)://"
    r"(?P<host>[^/:?\s]+)"
    r"(?::(?P<port>\d+))?"
    r"(?P<path>/[^?\s]*)?"
    r"(?:\?(?P<query>[^\s]*))?$"
)


def parse_url(raw: str) -> URL:
    """
    Parse a URL string into a structured `URL` value.

    - Scheme must be present (e.g. `http`, `https`, `ftp`).
    - Path defaults to `"/"` if not given.
    - Port is an int if given, else `None`.
    - Query is a dict; empty dict if no query string.

    Raises `ValueError` on malformed input.
    """
    if not isinstance(raw, str):
        raise TypeError(f"parse_url expects a string, got {type(raw).__name__}")
    m = _URL_RE.match(raw)
    if m is None:
        raise ValueError(f"not a valid URL: {raw!r}")
    scheme = m.group("scheme").lower()
    host = m.group("host").lower()
    port_s = m.group("port")
    port = int(port_s) if port_s is not None else None
    path = m.group("path") or "/"
    query_s = m.group("query") or ""
    query = _parse_query(query_s)
    return URL(scheme=scheme, host=host, port=port, path=path, query=query)


def _parse_query(qs: str) -> dict[str, str]:
    """Parse a query string like `a=1&b=2` into a dict. Ignores empty pairs."""
    out: dict[str, str] = {}
    if not qs:
        return out
    for pair in qs.split("&"):
        if not pair:
            continue
        if "=" in pair:
            k, _, v = pair.partition("=")
        else:
            k, v = pair, ""
        out[k] = v
    return out


def build_url(
    scheme: str,
    host: str,
    port: int | None = None,
    path: str = "/",
    query: dict[str, str] | None = None,
) -> str:
    """
    Reconstruct a URL string from its components.

    `build_url(**parse_url(s).__dict__)` should equal `s` for well-formed
    inputs (canonical spelling: lowercase scheme and host, explicit path).
    """
    if not scheme:
        raise ValueError("scheme cannot be empty")
    if not host:
        raise ValueError("host cannot be empty")
    if not path.startswith("/"):
        raise ValueError(f"path must start with '/', got {path!r}")
    port_part = f":{port}" if port is not None else ""
    query_part = ""
    if query:
        query_part = "?" + "&".join(f"{k}={v}" for k, v in query.items())
    return f"{scheme}://{host}{port_part}{path}{query_part}"


def is_secure(url: str) -> bool:
    """Return True iff the URL's scheme is `https`."""
    return parse_url(url).scheme == "https"


def domain_of(url: str) -> str:
    """Return the host (no port, no path) of the given URL."""
    return parse_url(url).host


def join_path(base: str, extra: str) -> str:
    """
    Append a path segment to a URL's path.

    - Handles leading/trailing slashes idempotently.
    - Preserves query string and port.
    - Does NOT support absolute `extra` paths (a `/`-prefixed `extra`
      is still appended as a segment, not treated as a replacement).
    """
    u = parse_url(base)
    left = u.path.rstrip("/")
    right = extra.lstrip("/")
    new_path = f"{left}/{right}" if right else (left or "/")
    if not new_path.startswith("/"):
        new_path = "/" + new_path
    return build_url(u.scheme, u.host, u.port, new_path, u.query)


def fetch_title(url: str) -> str:
    """
    Download the page at `url` and return the text inside the first
    `<title>...</title>` tag. If no title tag is found, return an empty
    string.

    Uses `urllib.request.urlopen` under the hood — tests should mock
    this out rather than making real network calls.
    """
    with urllib.request.urlopen(url) as resp:
        body = resp.read().decode("utf-8", errors="replace")
    m = re.search(r"<title>(.*?)</title>", body, flags=re.DOTALL | re.IGNORECASE)
    if m is None:
        return ""
    return m.group(1).strip()
