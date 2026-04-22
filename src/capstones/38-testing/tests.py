"""
Your pytest suite for `target.py`. See README.md for the full checklist.

Requirements your `verify.py` will check:

  [1] 15+ test functions, distributed across all six public functions of target.
  [2] At least 2 parametrized tests (each covering >= 5 rows).
  [3] At least 1 fixture (a function decorated with @pytest.fixture).
  [4] At least 1 test that uses unittest.mock.patch (or patch.object) to
      isolate `fetch_title`'s network call.
  [5] At least 1 Hypothesis property-based test with @given(...).
      State the property in a comment above it.

The stubs below are only starting points — delete, rename, or add freely
as long as the checkpoints are satisfied and every test passes under pytest.
"""

from __future__ import annotations

import pytest

from target import (
    URL,
    build_url,
    domain_of,
    fetch_title,
    is_secure,
    join_path,
    parse_url,
)


# ---------- [3] at least one fixture ----------

@pytest.fixture
def sample_url() -> str:
    """A canonical URL used by several tests below. Replace or extend as needed."""
    return "https://example.com:8080/path/to/thing?a=1&b=2"


# ---------- [1] example-based tests ----------
# Write 15+ direct, named tests across parse_url / build_url / is_secure /
# domain_of / join_path / fetch_title. Below are two starters — add your own.

def test_parse_url_scheme(sample_url):
    assert parse_url(sample_url).scheme == "https"


def test_is_secure_true_for_https():
    assert is_secure("https://example.com") is True


# ---------- [2] at least 2 parametrized tests (>= 5 rows each) ----------

@pytest.mark.parametrize("url, expected_host", [
    # fill in 5+ (url, expected_host) rows
])
def test_domain_of_parametrized(url, expected_host):
    assert domain_of(url) == expected_host


# ---------- [4] at least 1 test that patches fetch_title's network call ----------

def test_fetch_title_extracts_title():
    # Hint: patch target.urllib.request.urlopen; have it return a fake
    # response whose .read() returns bytes like b"<html><title>Hi</title></html>".
    ...


# ---------- [5] at least 1 Hypothesis property-based test ----------
# Property: ?  (state it here, then write the test)

# from hypothesis import given, strategies as st
# @given(...)
# def test_some_property(...):
#     ...
