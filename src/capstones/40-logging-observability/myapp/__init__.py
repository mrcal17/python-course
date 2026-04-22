"""
myapp — the application that imports mylib and configures logging centrally.

This is where logging IS allowed to be configured: exactly once, via
`configure_logging()`, using `logging.config.dictConfig`.

TASK:
  1. Create a module-level logger via `logging.getLogger(__name__)`.
  2. Implement `configure_logging(log_path: str)` that calls `dictConfig` with
     a configuration producing:

       - formatter "plain":  "%(levelname)s %(name)s: %(message)s" (or similar)
       - formatter "json":   an instance of `myapp.formatters.JsonFormatter`
                             (use the "()": "myapp.formatters.JsonFormatter"
                             factory form in dictConfig)
       - handler  "console": StreamHandler, level INFO, formatter "plain"
       - handler  "file":    FileHandler writing to `log_path`,
                             level WARNING, formatter "json"
       - root logger:        level DEBUG, handlers ["console", "file"]
       - disable_existing_loggers: False
       - version: 1

You can import `JsonFormatter` from `myapp.formatters` (which you also
implement — see that file).
"""

import logging
import logging.config

# TODO: module-level logger.
# log = ...


def configure_logging(log_path: str) -> None:
    """Configure logging for the application (called once at startup)."""
    # TODO: build the config dict and call logging.config.dictConfig(...).
    raise NotImplementedError
