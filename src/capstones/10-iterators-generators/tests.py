from __future__ import annotations

import json
import os
import tempfile
from itertools import count, islice

from starter import (
    batch,
    filter_records,
    read_jsonl,
    select_fields,
    summarize,
    tee_and_count,
    top_n,
)


# ---------- helpers ----------

def _write_jsonl(records):
    fd, path = tempfile.mkstemp(suffix=".jsonl", text=True)
    with os.fdopen(fd, "w") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")
    return path


def _infinite_records():
    """Infinite stream of dicts: {'i': 0, 'even': True}, {'i': 1, ...}, ..."""
    for i in count():
        yield {"i": i, "even": i % 2 == 0, "tag": "a" if i % 3 == 0 else "b"}


# ---------- read_jsonl ----------

def test_read_jsonl_basic():
    path = _write_jsonl([{"x": 1}, {"x": 2}, {"x": 3}])
    try:
        assert list(read_jsonl(path)) == [{"x": 1}, {"x": 2}, {"x": 3}]
    finally:
        os.unlink(path)


def test_read_jsonl_skips_blank_lines():
    fd, path = tempfile.mkstemp(suffix=".jsonl", text=True)
    with os.fdopen(fd, "w") as f:
        f.write('{"x": 1}\n\n{"x": 2}\n   \n')
    try:
        assert list(read_jsonl(path)) == [{"x": 1}, {"x": 2}]
    finally:
        os.unlink(path)


def test_read_jsonl_empty_file():
    fd, path = tempfile.mkstemp(suffix=".jsonl", text=True)
    os.close(fd)
    try:
        assert list(read_jsonl(path)) == []
    finally:
        os.unlink(path)


# ---------- filter_records ----------

def test_filter_records_basic():
    records = [{"x": 1}, {"x": 2}, {"x": 3}, {"x": 4}]
    result = list(filter_records(records, lambda r: r["x"] % 2 == 0))
    assert result == [{"x": 2}, {"x": 4}]


def test_filter_records_is_lazy_on_infinite():
    pipe = filter_records(_infinite_records(), lambda r: r["even"])
    first_three = list(islice(pipe, 3))
    assert first_three == [
        {"i": 0, "even": True, "tag": "a"},
        {"i": 2, "even": True, "tag": "b"},
        {"i": 4, "even": True, "tag": "b"},
    ]


# ---------- select_fields ----------

def test_select_fields_basic():
    records = [{"a": 1, "b": 2, "c": 3}, {"a": 10, "b": 20, "c": 30}]
    result = list(select_fields(records, ["a", "c"]))
    assert result == [{"a": 1, "c": 3}, {"a": 10, "c": 30}]


def test_select_fields_missing_fields_omitted():
    records = [{"a": 1, "b": 2}, {"a": 10}]
    result = list(select_fields(records, ["a", "b"]))
    assert result == [{"a": 1, "b": 2}, {"a": 10}]


def test_select_fields_is_lazy_on_infinite():
    pipe = select_fields(_infinite_records(), ["i"])
    first_two = list(islice(pipe, 2))
    assert first_two == [{"i": 0}, {"i": 1}]


# ---------- batch ----------

def test_batch_even_divide():
    result = list(batch([{"i": i} for i in range(4)], 2))
    assert result == [[{"i": 0}, {"i": 1}], [{"i": 2}, {"i": 3}]]


def test_batch_last_partial():
    result = list(batch([{"i": i} for i in range(5)], 2))
    assert result == [
        [{"i": 0}, {"i": 1}],
        [{"i": 2}, {"i": 3}],
        [{"i": 4}],
    ]


def test_batch_size_one():
    result = list(batch([{"a": 1}, {"a": 2}], 1))
    assert result == [[{"a": 1}], [{"a": 2}]]


def test_batch_rejects_zero_size():
    try:
        list(batch([{"a": 1}], 0))
    except ValueError:
        return
    raise AssertionError("expected ValueError for size=0")


def test_batch_is_lazy_on_infinite():
    pipe = batch(_infinite_records(), 3)
    first_two_batches = list(islice(pipe, 2))
    assert len(first_two_batches) == 2
    assert [r["i"] for r in first_two_batches[0]] == [0, 1, 2]
    assert [r["i"] for r in first_two_batches[1]] == [3, 4, 5]


def test_batch_empty_input():
    assert list(batch([], 3)) == []


# ---------- tee_and_count ----------

def test_tee_and_count_basic():
    records = [{"i": 1}, {"i": 2}, {"i": 3}]
    passthrough, get_count = tee_and_count(records)
    assert get_count() == 0
    assert next(passthrough) == {"i": 1}
    assert get_count() == 1
    assert next(passthrough) == {"i": 2}
    assert get_count() == 2


def test_tee_and_count_does_not_exhaust_source():
    # Source is a generator; tee_and_count should not consume it eagerly.
    def source():
        for i in range(3):
            yield {"i": i}
    passthrough, get_count = tee_and_count(source())
    # No pulls yet.
    assert get_count() == 0
    # Pull one.
    assert next(passthrough) == {"i": 0}
    assert get_count() == 1
    # Source not fully consumed — remaining values still available.
    rest = list(passthrough)
    assert rest == [{"i": 1}, {"i": 2}]
    assert get_count() == 3


def test_tee_and_count_with_infinite():
    passthrough, get_count = tee_and_count(_infinite_records())
    first_five = list(islice(passthrough, 5))
    assert [r["i"] for r in first_five] == [0, 1, 2, 3, 4]
    assert get_count() == 5


# ---------- summarize ----------

def test_summarize_count():
    records = [{"g": "a"}, {"g": "b"}, {"g": "a"}, {"g": "a"}]
    assert summarize(records, by="g", agg="count") == {"a": 3, "b": 1}


def test_summarize_sum():
    records = [{"g": "a", "v": 1}, {"g": "a", "v": 2}, {"g": "b", "v": 10}]
    assert summarize(records, by="g", agg="sum:v") == {"a": 3, "b": 10}


def test_summarize_avg():
    records = [{"g": "a", "v": 2}, {"g": "a", "v": 4}, {"g": "b", "v": 10}]
    assert summarize(records, by="g", agg="avg:v") == {"a": 3.0, "b": 10.0}


def test_summarize_min_max():
    records = [
        {"g": "a", "v": 5},
        {"g": "a", "v": 2},
        {"g": "a", "v": 8},
    ]
    assert summarize(records, by="g", agg="min:v") == {"a": 2}
    assert summarize(records, by="g", agg="max:v") == {"a": 8}


def test_summarize_missing_by_goes_to_none_bucket():
    records = [{"g": "a", "v": 1}, {"v": 2}, {"g": "a", "v": 3}]
    assert summarize(records, by="g", agg="sum:v") == {"a": 4, None: 2}


def test_summarize_missing_agg_field_skipped():
    records = [{"g": "a", "v": 1}, {"g": "a"}, {"g": "a", "v": 3}]
    # Missing 'v' skipped for sum, but not for count.
    assert summarize(records, by="g", agg="sum:v") == {"a": 4}
    assert summarize(records, by="g", agg="count") == {"a": 3}


# ---------- top_n ----------

def test_top_n_basic():
    records = [{"v": 3}, {"v": 1}, {"v": 5}, {"v": 2}, {"v": 4}]
    result = top_n(records, key_fn=lambda r: r["v"], n=3)
    assert result == [{"v": 5}, {"v": 4}, {"v": 3}]


def test_top_n_with_n_larger_than_input():
    records = [{"v": 1}, {"v": 2}]
    result = top_n(records, key_fn=lambda r: r["v"], n=10)
    assert result == [{"v": 2}, {"v": 1}]


def test_top_n_stable_ties():
    # All v equal: heapq.nlargest preserves insertion order.
    records = [{"id": "a", "v": 1}, {"id": "b", "v": 1}, {"id": "c", "v": 1}]
    result = top_n(records, key_fn=lambda r: r["v"], n=2)
    assert result == [{"id": "a", "v": 1}, {"id": "b", "v": 1}]


# ---------- integration ----------

def test_pipeline_filter_select_batch_on_file():
    records = [
        {"user": "alice", "score": 10, "tmp": "x"},
        {"user": "bob", "score": 3, "tmp": "x"},
        {"user": "carol", "score": 8, "tmp": "x"},
        {"user": "dave", "score": 1, "tmp": "x"},
        {"user": "eve", "score": 9, "tmp": "x"},
    ]
    path = _write_jsonl(records)
    try:
        pipe = read_jsonl(path)
        pipe = filter_records(pipe, lambda r: r["score"] >= 5)
        pipe = select_fields(pipe, ["user", "score"])
        batched = list(batch(pipe, 2))
        assert batched == [
            [{"user": "alice", "score": 10}, {"user": "carol", "score": 8}],
            [{"user": "eve", "score": 9}],
        ]
    finally:
        os.unlink(path)


def test_laziness_proof_infinite_pipeline():
    # Pipe an infinite generator through several stages, bound with islice,
    # and verify it completes quickly and correctly without materializing.
    pipe = _infinite_records()
    pipe = filter_records(pipe, lambda r: r["even"])
    pipe = select_fields(pipe, ["i", "tag"])
    pipe = batch(pipe, 2)
    first_three_batches = list(islice(pipe, 3))
    assert first_three_batches == [
        [{"i": 0, "tag": "a"}, {"i": 2, "tag": "b"}],
        [{"i": 4, "tag": "b"}, {"i": 6, "tag": "a"}],
        [{"i": 8, "tag": "b"}, {"i": 10, "tag": "b"}],
    ]


def test_tee_and_count_in_pipeline():
    records = [{"i": i} for i in range(10)]
    pipe = filter_records(records, lambda r: r["i"] % 2 == 0)
    passthrough, get_count = tee_and_count(pipe)
    # Pull 3 through.
    first_three = list(islice(passthrough, 3))
    assert [r["i"] for r in first_three] == [0, 2, 4]
    assert get_count() == 3
    # Drain the rest.
    rest = list(passthrough)
    assert [r["i"] for r in rest] == [6, 8]
    assert get_count() == 5


def test_summarize_then_top_n():
    records = [
        {"g": "a", "v": 3},
        {"g": "b", "v": 5},
        {"g": "c", "v": 1},
        {"g": "a", "v": 7},
        {"g": "b", "v": 2},
    ]
    sums = summarize(records, by="g", agg="sum:v")
    # sums: {"a": 10, "b": 7, "c": 1}
    as_records = [{"group": g, "total": t} for g, t in sums.items()]
    top = top_n(as_records, key_fn=lambda r: r["total"], n=2)
    assert top == [
        {"group": "a", "total": 10},
        {"group": "b", "total": 7},
    ]
