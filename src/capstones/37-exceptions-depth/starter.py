from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


class StageError(Exception):
    """Wraps a per-item stage failure with stage_name, item_index, original."""

    def __init__(
        self,
        stage_name: str,
        item_index: int,
        original: Exception,
    ) -> None:
        raise NotImplementedError


@dataclass
class PipelineResult:
    """Result of running a pipeline.

    `successes` is the list of items that passed every stage (final value).
    `failures` is an ExceptionGroup of StageError if any failed, else None.
    """

    successes: list
    failures: ExceptionGroup | None


class Pipeline:
    """Sequential pipeline of stages.

    Each stage is a callable `item -> new_item`. `run` processes every
    item through every stage, collecting per-item failures without aborting
    the batch (unless `fail_fast=True`, which raises on first failure).
    """

    def __init__(self, *stages: Callable[[Any], Any]) -> None:
        raise NotImplementedError

    def run(self, items: list, fail_fast: bool = False) -> PipelineResult:
        raise NotImplementedError
