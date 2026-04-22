# Module 38 Capstone: Testing a Tiny URL Library

## Goal

Take an un-tested module (`target.py` — a small URL parser and helpers) and write a comprehensive pytest suite that exercises every public function and uses every major technique from the module: plain-assert tests, parametrize, fixtures, `unittest.mock.patch`, and Hypothesis property-based testing. Your deliverable is `tests.py`. A provided `verify.py` structurally inspects your suite and runs it, and tells you which checkpoints you've hit.

## Why it matters

Writing tests for a module that already exists, from the outside, is the most common real-world testing task — it's how you add coverage to legacy code, how you onboard to a new codebase, and how you pin down a module's behavior before refactoring it. This capstone replicates that experience at miniature scale: you do not know what the author thought the edge cases were, and no one will hand you a spec. You have six public functions, their docstrings, and the contract implied by their signatures. Turn that into confidence.

The value of hitting every technique at once (not just one or two) is that you see the division of labor between them: example-based tests anchor specific contracts, parametrize keeps tables of similar cases cheap to maintain, fixtures share setup without coupling tests, mocks cut the suite free from I/O, and Hypothesis catches the cases you didn't think to write down.

## The target module

`target.py` contains six public functions and one dataclass:

| Function | Shape |
| --- | --- |
| `parse_url(raw: str) -> URL` | Parse into `URL(scheme, host, port, path, query)`. Raises `ValueError` on malformed input, `TypeError` on non-string. |
| `build_url(scheme, host, port=None, path="/", query=None) -> str` | Reverse of `parse_url`. Raises `ValueError` on missing scheme/host or non-`/`-prefixed path. |
| `is_secure(url: str) -> bool` | True iff scheme is `https`. |
| `domain_of(url: str) -> str` | The host (lowercase, no port). |
| `join_path(base: str, extra: str) -> str` | Append a path segment to a URL's path, handling slashes. |
| `fetch_title(url: str) -> str` | Download the page and return the first `<title>` tag's text. Uses `urllib.request.urlopen` — you must mock this. |

Do **not** modify `target.py` — treat it as a black box. Your tests call its public API and assert on its behavior.

## Checkpoints

Your `tests.py` must satisfy all five of the following. `verify.py` checks each one:

1. **15+ example-based tests.** At least 15 top-level functions named `test_*`, collectively covering all six public functions of `target`. Each test should have a focused name and one clear reason to fail.
2. **2+ parametrized tests, each with 5+ rows.** Use `@pytest.mark.parametrize` on at least two test functions, each covering at least five rows of data. Good candidates: `parse_url` with a table of `(input, expected_scheme, expected_host, ...)`; `is_secure` with a table of `(url, expected_bool)`; `join_path` with a table of `(base, extra, expected)`.
3. **1+ fixture.** Define at least one function decorated with `@pytest.fixture`. It can be as simple as a canonical URL string used by multiple tests — the point is that the fixture system is load-bearing for sharing setup. Use it in at least one test (pytest will complain if you don't).
4. **1+ `patch`-based test.** Use `unittest.mock.patch` (or `patch.object`) to isolate `fetch_title`'s network call. The test must not make a real HTTP request. Hint: `target.fetch_title` calls `urllib.request.urlopen`, so patch `"target.urllib.request.urlopen"` — the name as it lives inside `target`, not as it lives inside `urllib`.
5. **1+ Hypothesis property.** Import from `hypothesis` and decorate at least one test with `@given(...)`. State the property in a comment. A good candidate: a roundtrip — parse a URL string you built with `build_url`, and assert the parsed fields match what you passed in. Another: `is_secure(url) == url.lower().startswith("https://")`. Use `hypothesis.strategies` to generate the inputs.

## Rules

- Python 3.12+.
- Dependencies: `pytest`, `hypothesis`.
- All tests you write must pass under pytest.
- Do not modify `target.py` or `verify.py`.

## How to run

From this capstone directory:

```
pip install pytest hypothesis
python verify.py
```

`verify.py` will:

1. Parse `tests.py` as an AST and check the five structural checkpoints.
2. Run `pytest tests.py -v` and require every test to pass.

You want to see `ALL CHECKS PASSED` at the end. Iterate until it does.

Or run just the tests directly:

```
pytest tests.py -v
```

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — how do you know you're covering "all six" functions?</summary>

Write at least two tests per function, one for the happy path and one for an edge case. `parse_url` needs happy-path + malformed-input + missing-port. `build_url` needs happy-path + missing-scheme + bad-path. `is_secure` needs true + false. `domain_of` needs a simple host + a host with port (confirming the port is stripped). `join_path` needs trailing-slash + leading-slash + empty. `fetch_title` needs a mocked success + a mocked no-title response. That's already ~15.

</details>

<details>
<summary>Hint 2 — parametrizing `parse_url`</summary>

The full signature has five output fields. You can write one parametrized test that covers all of them by having rows of `(raw, scheme, host, port, path, query)` — or several narrower ones, each parametrized over a single output field. The narrower form gives better failure output (only the relevant assertion fails) but more decorator boilerplate. Pick one style and commit.

</details>

<details>
<summary>Hint 3 — mocking urlopen</summary>

`urlopen` returns an object that behaves both as a context manager (`with urlopen(...) as resp:`) and has a `.read()` method returning bytes. So your mock needs to support both:

```python
from unittest.mock import patch, MagicMock

fake_response = MagicMock()
fake_response.read.return_value = b"<html><title>Hi</title></html>"
fake_response.__enter__.return_value = fake_response
fake_response.__exit__.return_value = False

with patch("target.urllib.request.urlopen", return_value=fake_response):
    assert fetch_title("http://anything") == "Hi"
```

Note the patch target: `"target.urllib.request.urlopen"` — the path as it lives inside `target` (because `target.py` did `import urllib.request`, which binds `urllib` as an attribute of `target`).

</details>

<details>
<summary>Hint 4 — a good Hypothesis property</summary>

The easiest property for this capstone is a **roundtrip**: given arbitrary components, `parse_url(build_url(...))` should give back the same components. Tricky bits: you have to constrain the inputs so `build_url` accepts them (scheme is a valid-looking identifier, host has no forbidden characters, path starts with `/` and has no spaces, etc.). Start with narrow strategies — `st.sampled_from(["http", "https"])` for the scheme, `st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789.", min_size=3)` for the host — and widen them only if you want. Minimal is fine; the point is to show one honest property, not to test every corner.

Alternative property (easier): for any https URL string, `is_secure(url)` is True. You have to generate valid-looking https URLs — but the property is trivially true once you do, which defeats the point. A slightly richer one: `is_secure(build_url(scheme, host)) == (scheme == "https")`, run over both `"http"` and `"https"` via `st.sampled_from`.

</details>

<details>
<summary>Hint 5 — one pitfall with Hypothesis</summary>

Hypothesis will try hard to make your test fail. If your strategy generates a string with a space in it, `build_url` will likely raise `ValueError` and Hypothesis will report that as a failing example — even though the "bug" is in your input strategy, not in `target`. Narrow the alphabet. If you genuinely want Hypothesis to skip rows that happen to be invalid, use `assume(...)` from `hypothesis` inside the test: `assume(" " not in host)`.

</details>

## Reference

See the module for concept refreshers: `../../content/modules/38-testing/index.mdx`
