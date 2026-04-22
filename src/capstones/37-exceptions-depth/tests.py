from __future__ import annotations

from starter import Pipeline, PipelineResult, StageError


# ---------- Stage helpers used in tests ----------

def parse_int(s):
    return int(s)


def double(x):
    return x * 2


def add_one(x):
    return x + 1


def to_str(x):
    return str(x)


def always_fail(x):
    raise RuntimeError("always_fail")


def fail_on_three(x):
    if x == 3:
        raise ValueError("no threes")
    return x


# ---------- StageError ----------

def test_stage_error_stores_stage_name():
    orig = ValueError("x")
    e = StageError("parse", 7, orig)
    assert e.stage_name == "parse"


def test_stage_error_stores_item_index():
    orig = ValueError("x")
    e = StageError("parse", 7, orig)
    assert e.item_index == 7


def test_stage_error_stores_original():
    orig = ValueError("x")
    e = StageError("parse", 7, orig)
    assert e.original is orig


def test_stage_error_is_exception():
    orig = ValueError("x")
    e = StageError("parse", 7, orig)
    assert isinstance(e, Exception)


def test_stage_error_has_useful_message():
    orig = ValueError("bad input")
    e = StageError("parse", 2, orig)
    # str(e) should mention the stage name, index, and original message somewhere
    s = str(e)
    assert "parse" in s
    assert "2" in s


# ---------- Pipeline: happy path ----------

def test_pipeline_empty_items_returns_empty_result():
    p = Pipeline(parse_int, double)
    result = p.run([])
    assert isinstance(result, PipelineResult)
    assert result.successes == []
    assert result.failures is None


def test_pipeline_single_stage_all_succeed():
    p = Pipeline(double)
    result = p.run([1, 2, 3])
    assert result.successes == [2, 4, 6]
    assert result.failures is None


def test_pipeline_multiple_stages_all_succeed():
    p = Pipeline(parse_int, double, add_one)
    result = p.run(["1", "2", "3"])
    assert result.successes == [3, 5, 7]  # ((int + 0)*2)+1
    assert result.failures is None


def test_pipeline_stages_run_in_declared_order():
    # double then add_one is different from add_one then double
    p1 = Pipeline(double, add_one)
    p2 = Pipeline(add_one, double)
    assert p1.run([1]).successes == [3]   # (1*2)+1 = 3
    assert p2.run([1]).successes == [4]   # (1+1)*2 = 4


def test_pipeline_zero_stages_returns_items_unchanged():
    p = Pipeline()
    result = p.run([1, 2, 3])
    assert result.successes == [1, 2, 3]
    assert result.failures is None


# ---------- Pipeline: mixed success/failure ----------

def test_pipeline_one_item_fails_rest_succeed():
    p = Pipeline(parse_int, double)
    result = p.run(["1", "oops", "3"])
    assert result.successes == [2, 6]
    assert result.failures is not None
    assert isinstance(result.failures, ExceptionGroup)
    assert len(result.failures.exceptions) == 1


def test_pipeline_failure_is_wrapped_as_stage_error():
    p = Pipeline(parse_int)
    result = p.run(["oops"])
    assert result.failures is not None
    inner = result.failures.exceptions[0]
    assert isinstance(inner, StageError)


def test_pipeline_stage_error_has_correct_stage_name():
    p = Pipeline(parse_int, double)
    result = p.run(["1", "bad"])
    inner = result.failures.exceptions[0]
    assert inner.stage_name == "parse_int"


def test_pipeline_stage_error_has_correct_item_index():
    p = Pipeline(parse_int)
    result = p.run(["1", "2", "nope", "4"])
    inner = result.failures.exceptions[0]
    assert inner.item_index == 2


def test_pipeline_chaining_preserves_original_as_cause():
    p = Pipeline(parse_int)
    result = p.run(["oops"])
    inner = result.failures.exceptions[0]
    # __cause__ must be the original exception (set by `raise ... from e`)
    assert inner.__cause__ is not None
    assert isinstance(inner.__cause__, ValueError)
    assert inner.original is inner.__cause__


def test_pipeline_failure_at_later_stage_is_attributed_correctly():
    # parse_int succeeds, fail_on_three raises for item 3.
    p = Pipeline(parse_int, fail_on_three)
    result = p.run(["1", "2", "3", "4"])
    inner = result.failures.exceptions[0]
    assert inner.stage_name == "fail_on_three"
    assert inner.item_index == 2  # zero-based index of "3"
    assert isinstance(inner.__cause__, ValueError)


def test_pipeline_failed_item_does_not_continue_through_later_stages():
    # If add_one ran after double on the failing item, the recorded cause
    # would be from add_one — but it should stop at double.
    visited = []

    def track_double(x):
        visited.append(("double", x))
        return x * 2

    def always_boom(x):
        visited.append(("boom", x))
        raise RuntimeError("boom")

    def never_reached(x):
        visited.append(("never", x))
        return x

    p = Pipeline(track_double, always_boom, never_reached)
    p.run([1])
    # never_reached must not have been called
    assert ("never", 2) not in visited
    assert ("never", 1) not in visited


def test_pipeline_multiple_failures_all_collected():
    p = Pipeline(parse_int)
    result = p.run(["1", "oops", "3", "bad"])
    assert result.successes == [1, 3]
    assert result.failures is not None
    assert len(result.failures.exceptions) == 2


def test_pipeline_failures_preserve_original_order():
    p = Pipeline(parse_int)
    result = p.run(["x", "1", "y", "2", "z"])
    indexes = [e.item_index for e in result.failures.exceptions]
    assert indexes == [0, 2, 4]


def test_pipeline_all_items_fail():
    p = Pipeline(always_fail)
    result = p.run([1, 2, 3])
    assert result.successes == []
    assert result.failures is not None
    assert len(result.failures.exceptions) == 3


# ---------- Pipeline: fail_fast ----------

def test_pipeline_fail_fast_raises_on_first_error():
    p = Pipeline(parse_int)
    raised = None
    try:
        p.run(["1", "oops", "3"], fail_fast=True)
    except StageError as e:
        raised = e
    assert raised is not None
    assert raised.stage_name == "parse_int"
    assert raised.item_index == 1


def test_pipeline_fail_fast_preserves_chaining():
    p = Pipeline(parse_int)
    raised = None
    try:
        p.run(["oops"], fail_fast=True)
    except StageError as e:
        raised = e
    assert raised is not None
    assert isinstance(raised.__cause__, ValueError)


def test_pipeline_fail_fast_stops_processing():
    seen = []

    def track(x):
        seen.append(x)
        return x

    p = Pipeline(track, fail_on_three, track)
    try:
        p.run([1, 2, 3, 4, 5], fail_fast=True)
    except StageError:
        pass
    # The first `track` should have seen 1, 2, 3 and then stopped.
    # The second `track` should have seen 1, 2 (item 3 never reaches it).
    assert 4 not in seen
    assert 5 not in seen


def test_pipeline_fail_fast_all_success_returns_normally():
    p = Pipeline(parse_int)
    result = p.run(["1", "2", "3"], fail_fast=True)
    assert result.successes == [1, 2, 3]
    assert result.failures is None


# ---------- Pipeline: failures field shape ----------

def test_pipeline_failures_is_exception_group_when_any_fail():
    p = Pipeline(parse_int)
    result = p.run(["1", "bad"])
    assert isinstance(result.failures, ExceptionGroup)


def test_pipeline_failures_is_none_when_all_succeed():
    p = Pipeline(parse_int)
    result = p.run(["1", "2"])
    assert result.failures is None


def test_pipeline_result_is_dataclass_with_expected_fields():
    import dataclasses
    assert dataclasses.is_dataclass(PipelineResult)
    field_names = {f.name for f in dataclasses.fields(PipelineResult)}
    assert field_names == {"successes", "failures"}


# ---------- except* consumption ----------

def test_pipeline_failures_can_be_handled_with_except_star():
    p = Pipeline(parse_int, fail_on_three)
    result = p.run(["1", "2", "3", "bad", "5"])
    # Re-raise the group and partition with except*.
    value_errors = []
    other_errors = []
    try:
        raise result.failures
    except* StageError as eg:
        for se in eg.exceptions:
            if isinstance(se.__cause__, ValueError):
                value_errors.append(se)
            else:
                other_errors.append(se)
    # Both failures are wrapped in StageError whose __cause__ is ValueError
    # ("bad" fails parse_int with ValueError; "3" fails fail_on_three with ValueError).
    assert len(value_errors) == 2
    assert len(other_errors) == 0
