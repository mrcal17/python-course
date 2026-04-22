"""
myapp.formatters — custom logging formatters used by dictConfig.

TASK: implement `JsonFormatter`, a `logging.Formatter` subclass whose `format`
method returns a JSON object (one line, no trailing newline; the handler adds
the newline) with at least these fields:

    {
        "level":   "<levelname>",    e.g. "WARNING"
        "logger":  "<logger name>",  e.g. "mylib.core"
        "message": "<rendered msg>", the result of record.getMessage()
    }

You may include additional fields (timestamp, etc.), but keep the three above
present. Do not include trailing whitespace or a trailing newline — the
StreamHandler / FileHandler adds the newline itself.
"""

import json
import logging


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        # TODO: build a dict with "level", "logger", "message" (at minimum)
        # and return json.dumps(that_dict).
        raise NotImplementedError
