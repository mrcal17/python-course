"""
mylib — a tiny fictitious library used to practice Python logging.

RULES FOR YOU (the student) IN THIS FILE:
  - Attach a NullHandler to this package's logger.
  - Re-export `process` from the submodule where it lives.
  - Do NOT call logging.basicConfig, do NOT add handlers anywhere but on this
    package's own logger, do NOT set levels on the root logger.

The one and only thing a library is allowed to do at import time, logging-wise,
is attach a NullHandler to its own package-level logger. That silences the
"no handlers could be found" fallback without affecting the root or any other
library. See Module 40 Section 5 ("Logging from libraries (the rule)").
"""

import logging

# TODO: attach a NullHandler to this package's logger.
# Hint: logging.getLogger(__name__).addHandler(...)

# TODO: re-export `process` from the submodule it lives in so that callers can
# write `from mylib import process`.

__all__ = ["process"]
