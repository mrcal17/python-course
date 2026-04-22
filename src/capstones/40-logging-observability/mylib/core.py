"""
mylib.core — the one function the library exposes.

TASK:
  1. Get a logger named after this module (via `logging.getLogger(__name__)`).
  2. Implement `process(item)` with the following behavior:

       - Emit an INFO record at entry, including a representation of `item`.
       - If `item is None`:         emit ERROR,   return -1
       - If `item` is an empty
         string or empty iterable:  emit WARNING, return 0
       - Otherwise:                 return len(item)

     The INFO record should fire on every call. The WARNING/ERROR records
     fire only in their respective cases.

DO NOT configure handlers, formatters, or levels in this module. Your library
emits records; the application routes them.
"""

import logging

# TODO: create a module-level logger.
# log = ...


def process(item):
    """Process one input, emitting log records as described in the module docstring."""
    # TODO: implement per the rules above.
    raise NotImplementedError
