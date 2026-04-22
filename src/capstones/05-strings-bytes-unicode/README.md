# Module 5 Capstone: `parse_csv`

## Goal

Build a CSV parser from scratch — without using the standard library's `csv` module — that accepts both text and bytes input, handles quoted fields with embedded commas, newlines, and escaped quotes, and optionally normalizes Unicode in the output. By the end of this exercise you'll have written a small recursive-descent-style parser that exercises `str` / `bytes` interop, `.decode()`, `unicodedata.normalize`, and careful character-level state handling — every major theme of this module.

## Why it matters

CSV is the single most common "structured text" format in the wild and the one everyone thinks is simple until they hit their first cell containing a comma, a newline, or a quote. Writing the parser once — end to end, without deferring to `csv.reader` — forces you to confront every Unicode and bytes question the module covered:

- How does bytes input reach string processing? (`.decode(encoding)`)
- What's the difference between "split on commas" and "split respecting quotes"?
- How do embedded newlines inside quoted fields interact with line numbering in error messages?
- When is normalization the caller's job, and when is it yours?

The stdlib `csv` module already solves all of this. The point is not to replace it; the point is to understand what it does.

## The function

```python
def parse_csv(
    text: str | bytes,
    *,
    encoding: str = "utf-8",
    normalize: str | None = None,
) -> list[dict[str, str]]:
    ...
```

**Parameters:**

- `text` — the CSV document, as either a `str` or `bytes`. If `bytes`, decode with `encoding`.
- `encoding` — codec name used to decode `text` when it is `bytes`. Default `"utf-8"`. Tests exercise `"latin-1"` as well. Ignored when `text` is already `str`.
- `normalize` — if not `None`, must be one of `"NFC"`, `"NFD"`, `"NFKC"`, `"NFKD"`. When set, each field value in the output (both keys and values) is passed through `unicodedata.normalize(normalize, field)`.

**Returns:** a list of dicts, one per data row. Each dict maps header name → field value as strings. The first row of the CSV is treated as the header and does not appear as a data row.

## CSV rules to handle

1. Fields are separated by commas (`,`).
2. Rows are separated by newlines (`\n`). Carriage returns (`\r`) immediately before `\n` are part of the line terminator and are not included in field values.
3. A field may be quoted by wrapping it in double quotes (`"`). Inside a quoted field:
   - Commas are literal (not separators).
   - Newlines are literal (the field spans multiple lines in the source).
   - A literal double quote is written as two double quotes (`""`).
4. A field without quotes runs until the next comma or newline. Its value is the raw characters (no unescaping).
5. The header row defines the column names. All data rows must have the same number of fields as the header; mismatched counts raise `ValueError`.
6. An empty input, or an input containing only the header, produces `[]`.
7. A trailing newline after the last row is allowed (and common) — it does not produce an empty row.
8. Malformed input (e.g. an unterminated quoted field, a stray quote after a field's closing quote) raises `ValueError`. The error message should include a line number (1-indexed, counting embedded newlines inside quoted fields too) to make debugging possible.

## Rules

- Python 3.12+.
- Standard library only. **Do not use `csv`, `io.StringIO`-as-csv-shim, `pandas`, or any other library that does CSV parsing for you.** You may use `unicodedata` for normalization.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — handle the bytes-vs-str question first, at the top</summary>

The clean pattern is: decode once, at the entry of the function, if input is `bytes`. From that point on your parser works on a single `str`. Conflating "am I parsing bytes or text?" with "am I inside a quoted field?" inside the main loop will melt your brain.

```python
if isinstance(text, bytes):
    text = text.decode(encoding)
```

After this line, the rest of the function only has to think about `str`.

</details>

<details>
<summary>Hint 2 — parse character-by-character with a small state machine</summary>

Trying to use `str.split(",")` or `str.splitlines()` won't work because quoted fields can contain both commas and newlines. The standard approach is a character-level loop with two states:

- **OUTSIDE** a quoted field: a comma ends the current field, a newline ends the current row, everything else is appended to the current field.
- **INSIDE** a quoted field: a double quote either ends the field (if the *next* character is not also a quote) or is an escaped quote (if it's followed by another quote, which you consume and append as a literal `"`).

Keep the current field as a `list[str]` that you `"".join()` when the field ends, or as a growing string — both work, `list` is slightly faster for long fields.

</details>

<details>
<summary>Hint 3 — the two-quote escape is easier with a peek</summary>

When you're inside a quoted field and you hit a `"`, look at the next character:

- If it's another `"`, you have an escaped quote. Append one `"` to the field and skip both characters.
- Otherwise, the quoted field has ended. The very next character should be either a comma, a newline, or end-of-input. Anything else is malformed.

Using an index variable (`i = 0; while i < len(text):`) rather than a `for` loop makes peeking trivial — `text[i+1]` works as long as you bounds-check.

</details>

<details>
<summary>Hint 4 — line numbers track embedded newlines too</summary>

A reader staring at the CSV on screen cares about the *source* line number, not the parsed-row number. If a malformed row lives on source line 7 because row 3 contained a 4-line quoted field, your error should say line 7. Keep a `line = 1` counter and increment it every time you consume a `\n` (whether inside a quoted field or not).

</details>

<details>
<summary>Hint 5 — normalization, if requested, is a post-processing pass</summary>

Do the parsing in whatever composition the source uses. Then, at the very end — after you have the list of dicts — if `normalize` is not `None`, rebuild the list with each key and value passed through `unicodedata.normalize(normalize, ...)`. Doing it in two phases keeps the parser simple and the normalization logic isolated.

```python
if normalize is not None:
    rows = [
        {unicodedata.normalize(normalize, k): unicodedata.normalize(normalize, v)
         for k, v in row.items()}
        for row in rows
    ]
```

</details>

## Reference

See the lecture for concept refreshers: `../lecture.mdx`
