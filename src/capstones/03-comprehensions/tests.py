from __future__ import annotations

from itertools import count, islice

from starter import filter_rows, project, group_by, top_n, summarize


# ---------- Fixtures ----------

def _people():
    return [
        {"name": "alice", "age": 30, "dept": "eng", "salary": 120},
        {"name": "bob", "age": 25, "dept": "eng", "salary": 90},
        {"name": "carol", "age": 40, "dept": "sales", "salary": 110},
        {"name": "dave", "age": 35, "dept": "sales", "salary": 95},
        {"name": "eve", "age": 28, "dept": "eng", "salary": 100},
    ]


# ---------- filter_rows ----------

def test_filter_rows_keeps_matching():
    rows = _people()
    result = list(filter_rows(rows, lambda r: r["dept"] == "eng"))
    assert [r["name"] for r in result] == ["alice", "bob", "eve"]


def test_filter_rows_all_filtered_out():
    rows = _people()
    result = list(filter_rows(rows, lambda r: r["age"] > 100))
    assert result == []


def test_filter_rows_all_kept():
    rows = _people()
    result = list(filter_rows(rows, lambda r: r["age"] > 0))
    assert len(result) == 5


def test_filter_rows_empty_input():
    result = list(filter_rows([], lambda r: True))
    assert result == []


def test_filter_rows_is_lazy_single_pass():
    # Pass a generator (single-shot iterator). filter_rows should return a
    # generator that consumes the iterator only on iteration.
    src = iter(_people())
    filtered = filter_rows(src, lambda r: r["dept"] == "eng")
    # Consuming `filtered` drains `src` as it goes.
    first_pass = list(filtered)
    # After consuming, both `filtered` and `src` are exhausted — a correct
    # implementation did not pre-materialize them.
    second_pass = list(filtered)
    assert second_pass == []
    assert list(src) == []
    assert [r["name"] for r in first_pass] == ["alice", "bob", "eve"]


def test_filter_rows_streams_infinite_source():
    # If filter_rows eagerly consumed its input, this would hang forever.
    # A correctly lazy implementation terminates because we only take 3.
    infinite = ({"n": i} for i in count())
    filtered = filter_rows(infinite, lambda r: r["n"] % 2 == 0)
    first_three = list(islice(filtered, 3))
    assert first_three == [{"n": 0}, {"n": 2}, {"n": 4}]


def test_filter_rows_returns_iterator_not_list():
    # The return value should be an iterator (generator), not a list.
    result = filter_rows(_people(), lambda r: True)
    assert not isinstance(result, list)
    assert iter(result) is result  # generators are their own iterator


# ---------- project ----------

def test_project_keeps_listed_fields():
    rows = _people()
    result = list(project(rows, ["name", "age"]))
    assert result[0] == {"name": "alice", "age": 30}
    assert all(set(r.keys()) == {"name", "age"} for r in result)


def test_project_preserves_row_count():
    rows = _people()
    result = list(project(rows, ["name"]))
    assert len(result) == 5


def test_project_empty_fields():
    rows = _people()
    result = list(project(rows, []))
    assert result == [{}, {}, {}, {}, {}]


def test_project_missing_field_skipped():
    rows = [{"a": 1}, {"a": 2, "b": 3}]
    result = list(project(rows, ["a", "b"]))
    # Row 1 lacks "b"; it should be silently skipped, not raise.
    assert result == [{"a": 1}, {"a": 2, "b": 3}]


def test_project_is_lazy():
    infinite = ({"n": i, "other": i * 10} for i in count())
    projected = project(infinite, ["n"])
    first_three = list(islice(projected, 3))
    assert first_three == [{"n": 0}, {"n": 1}, {"n": 2}]


def test_project_returns_new_dicts():
    # Projecting should not alias the input dicts — mutating a projected row
    # must not mutate the original row.
    src = [{"a": 1, "b": 2}]
    projected = list(project(src, ["a"]))
    projected[0]["a"] = 999
    assert src[0]["a"] == 1


# ---------- group_by ----------

def test_group_by_basic():
    rows = _people()
    groups = group_by(rows, lambda r: r["dept"])
    assert set(groups.keys()) == {"eng", "sales"}
    assert len(groups["eng"]) == 3
    assert len(groups["sales"]) == 2


def test_group_by_preserves_order_within_group():
    rows = _people()
    groups = group_by(rows, lambda r: r["dept"])
    assert [r["name"] for r in groups["eng"]] == ["alice", "bob", "eve"]
    assert [r["name"] for r in groups["sales"]] == ["carol", "dave"]


def test_group_by_single_group():
    rows = _people()
    groups = group_by(rows, lambda r: "all")
    assert list(groups.keys()) == ["all"]
    assert len(groups["all"]) == 5


def test_group_by_all_unique_keys():
    rows = _people()
    groups = group_by(rows, lambda r: r["name"])
    assert len(groups) == 5
    assert all(len(v) == 1 for v in groups.values())


def test_group_by_empty_input():
    assert group_by([], lambda r: r["dept"]) == {}


def test_group_by_returns_dict():
    groups = group_by(_people(), lambda r: r["dept"])
    assert isinstance(groups, dict)


# ---------- top_n ----------

def test_top_n_by_salary_descending():
    result = top_n(_people(), lambda r: r["salary"], 3)
    assert [r["name"] for r in result] == ["alice", "carol", "eve"]


def test_top_n_one():
    result = top_n(_people(), lambda r: r["salary"], 1)
    assert len(result) == 1
    assert result[0]["name"] == "alice"


def test_top_n_zero():
    result = top_n(_people(), lambda r: r["salary"], 0)
    assert result == []


def test_top_n_larger_than_input():
    result = top_n(_people(), lambda r: r["salary"], 999)
    assert len(result) == 5
    assert [r["name"] for r in result] == ["alice", "carol", "eve", "dave", "bob"]


def test_top_n_empty_input():
    assert top_n([], lambda r: r["salary"], 3) == []


def test_top_n_returns_list():
    assert isinstance(top_n(_people(), lambda r: r["salary"], 2), list)


# ---------- summarize ----------

def test_summarize_count_per_dept():
    result = summarize(_people(), by="dept", agg=len)
    assert result == {"eng": 3, "sales": 2}


def test_summarize_avg_salary_per_dept():
    result = summarize(
        _people(),
        by="dept",
        agg=lambda group: sum(r["salary"] for r in group) / len(group),
    )
    # eng: (120 + 90 + 100) / 3 = 103.33..
    # sales: (110 + 95) / 2 = 102.5
    assert abs(result["eng"] - 310 / 3) < 1e-9
    assert result["sales"] == 102.5


def test_summarize_max_age_per_dept():
    result = summarize(
        _people(),
        by="dept",
        agg=lambda group: max(r["age"] for r in group),
    )
    assert result == {"eng": 30, "sales": 40}


def test_summarize_empty_input():
    assert summarize([], by="dept", agg=len) == {}


# ---------- Composition ----------

def test_chain_filter_project_top_n():
    rows = _people()
    # Engineers only, project name + salary, take top 2 by salary.
    pipeline = top_n(
        project(filter_rows(rows, lambda r: r["dept"] == "eng"), ["name", "salary"]),
        key_fn=lambda r: r["salary"],
        n=2,
    )
    assert pipeline == [
        {"name": "alice", "salary": 120},
        {"name": "eve", "salary": 100},
    ]


def test_chain_filter_then_summarize():
    rows = _people()
    # Only people 30+; count by dept.
    filtered = filter_rows(rows, lambda r: r["age"] >= 30)
    result = summarize(filtered, by="dept", agg=len)
    assert result == {"eng": 1, "sales": 2}


def test_lazy_chain_on_infinite_source():
    # If filter_rows or project consumed eagerly, this would hang forever.
    infinite = ({"n": i, "parity": "even" if i % 2 == 0 else "odd"} for i in count())
    evens = filter_rows(infinite, lambda r: r["parity"] == "even")
    projected = project(evens, ["n"])
    first_three = list(islice(projected, 3))
    assert first_three == [{"n": 0}, {"n": 2}, {"n": 4}]
