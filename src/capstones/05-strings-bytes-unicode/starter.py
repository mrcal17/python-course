from __future__ import annotations


def parse_csv(
    text: str | bytes,
    *,
    encoding: str = "utf-8",
    normalize: str | None = None,
) -> list[dict[str, str]]:
    """Parse a CSV document into a list of dicts keyed by header.

    Parameters
    ----------
    text:
        The CSV document, as either a ``str`` or ``bytes``. ``bytes`` input
        is decoded with ``encoding``. ``str`` input is used as-is.
    encoding:
        Codec name used to decode ``text`` when it is ``bytes``. Default
        ``"utf-8"``. Ignored when ``text`` is a ``str``.
    normalize:
        If not ``None``, must be one of ``"NFC"``, ``"NFD"``, ``"NFKC"``,
        ``"NFKD"``. When set, every field value (and header name) in the
        returned rows is passed through ``unicodedata.normalize(normalize, ...)``.

    Returns
    -------
    A list of dicts, one per data row, mapping header name to field value.
    The first row of the CSV is consumed as the header and does not appear
    as a data row.

    Raises
    ------
    ValueError
        On malformed input (unterminated quoted field, stray character after
        a closing quote, or a data row with a different number of fields
        than the header). The message includes a 1-indexed source line
        number, counting embedded newlines inside quoted fields as well.
    """
    raise NotImplementedError


# You may find a helper like this useful for the character-by-character loop.
# Feel free to delete it and structure the solution however you like.
class _Scanner:
    """Optional helper: a small cursor over a string with peek/advance."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.i = 0
        self.line = 1

    def peek(self, offset: int = 0) -> str | None:
        j = self.i + offset
        return self.text[j] if j < len(self.text) else None

    def advance(self) -> str:
        ch = self.text[self.i]
        self.i += 1
        if ch == "\n":
            self.line += 1
        return ch

    def at_end(self) -> bool:
        return self.i >= len(self.text)
