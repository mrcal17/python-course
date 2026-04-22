from __future__ import annotations

import pytest

from starter import MultiIndex


# ---------- Construction / empty state ----------

def test_new_store_has_length_zero():
    store = MultiIndex()
    assert len(store) == 0


def test_new_store_contains_nothing():
    store = MultiIndex()
    assert 1 not in store
    assert "any-id" not in store


def test_new_store_iterates_empty():
    store = MultiIndex()
    assert list(store) == []


def test_get_on_empty_raises_keyerror():
    store = MultiIndex()
    with pytest.raises(KeyError):
        store.get(1)


def test_delete_on_empty_raises_keyerror():
    store = MultiIndex()
    with pytest.raises(KeyError):
        store.delete(1)


# ---------- insert + get round-trip ----------

def test_insert_then_get_returns_record():
    store = MultiIndex()
    store.insert({"id": 1, "name": "alice", "age": 30})
    assert store.get(1) == {"id": 1, "name": "alice", "age": 30}


def test_insert_increments_length():
    store = MultiIndex()
    store.insert({"id": 1, "name": "alice"})
    store.insert({"id": 2, "name": "bob"})
    assert len(store) == 2


def test_contains_after_insert():
    store = MultiIndex()
    store.insert({"id": "a1", "name": "alice"})
    assert "a1" in store
    assert "missing" not in store


def test_insert_duplicate_id_raises_valueerror():
    store = MultiIndex()
    store.insert({"id": 1, "name": "alice"})
    with pytest.raises(ValueError):
        store.insert({"id": 1, "name": "different"})


def test_insert_without_id_field_raises_valueerror():
    store = MultiIndex()
    with pytest.raises(ValueError):
        store.insert({"name": "no id here"})


# ---------- __iter__ preserves insertion order ----------

def test_iter_yields_records_in_insertion_order():
    store = MultiIndex()
    store.insert({"id": 3, "name": "c"})
    store.insert({"id": 1, "name": "a"})
    store.insert({"id": 2, "name": "b"})
    assert [r["id"] for r in store] == [3, 1, 2]


def test_iter_yields_full_records():
    store = MultiIndex()
    store.insert({"id": 1, "name": "alice", "age": 30})
    records = list(store)
    assert records == [{"id": 1, "name": "alice", "age": 30}]


# ---------- index / where basics ----------

def test_where_on_indexed_field_returns_matches():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.insert({"id": 2, "color": "blue"})
    store.insert({"id": 3, "color": "red"})
    store.index("color")
    result = store.where("color", "red")
    assert {r["id"] for r in result} == {1, 3}


def test_where_returns_empty_list_for_missing_value():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.index("color")
    assert store.where("color", "green") == []


def test_where_on_non_indexed_field_raises_keyerror():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    with pytest.raises(KeyError):
        store.where("color", "red")


def test_index_built_after_inserts_sees_existing_records():
    # index() must backfill from already-inserted records.
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.insert({"id": 2, "color": "blue"})
    store.index("color")
    assert {r["id"] for r in store.where("color", "red")} == {1}
    assert {r["id"] for r in store.where("color", "blue")} == {2}


def test_index_is_idempotent():
    # Calling index() twice on the same field is a no-op, not an error.
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.index("color")
    store.index("color")
    assert {r["id"] for r in store.where("color", "red")} == {1}


def test_index_maintained_on_subsequent_inserts():
    store = MultiIndex()
    store.index("color")
    store.insert({"id": 1, "color": "red"})
    store.insert({"id": 2, "color": "red"})
    assert {r["id"] for r in store.where("color", "red")} == {1, 2}


# ---------- index consistency after deletes ----------

def test_delete_removes_from_records():
    store = MultiIndex()
    store.insert({"id": 1, "name": "alice"})
    store.delete(1)
    assert 1 not in store
    assert len(store) == 0


def test_delete_updates_index():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.insert({"id": 2, "color": "red"})
    store.index("color")
    store.delete(1)
    assert {r["id"] for r in store.where("color", "red")} == {2}


def test_delete_last_record_with_value_makes_where_empty():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.index("color")
    store.delete(1)
    assert store.where("color", "red") == []


def test_delete_nonexistent_raises_keyerror():
    store = MultiIndex()
    store.insert({"id": 1, "name": "alice"})
    with pytest.raises(KeyError):
        store.delete(999)


# ---------- distinct ----------

def test_distinct_on_indexed_field():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.insert({"id": 2, "color": "blue"})
    store.insert({"id": 3, "color": "red"})
    store.index("color")
    assert store.distinct("color") == {"red", "blue"}


def test_distinct_on_non_indexed_field_still_works():
    # distinct does not require the field to be indexed.
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.insert({"id": 2, "color": "blue"})
    assert store.distinct("color") == {"red", "blue"}


def test_distinct_skips_records_missing_the_field():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.insert({"id": 2})  # no color
    store.insert({"id": 3, "color": "blue"})
    assert store.distinct("color") == {"red", "blue"}


def test_distinct_returns_empty_set_for_unknown_field():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    assert store.distinct("nonexistent_field") == set()


def test_distinct_after_delete_omits_removed_value():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.insert({"id": 2, "color": "blue"})
    store.index("color")
    store.delete(1)
    assert store.distinct("color") == {"blue"}


# ---------- multiple indexes ----------

def test_multiple_indexes_on_same_store():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red", "size": "S"})
    store.insert({"id": 2, "color": "red", "size": "L"})
    store.insert({"id": 3, "color": "blue", "size": "S"})
    store.index("color")
    store.index("size")
    assert {r["id"] for r in store.where("color", "red")} == {1, 2}
    assert {r["id"] for r in store.where("size", "S")} == {1, 3}


def test_records_missing_indexed_field_not_in_any_bucket():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red"})
    store.insert({"id": 2})  # no color
    store.index("color")
    # id=2 should not appear in any where() result for color.
    assert {r["id"] for r in store.where("color", "red")} == {1}
    assert store.distinct("color") == {"red"}


def test_where_result_records_are_full_dicts():
    store = MultiIndex()
    store.insert({"id": 1, "color": "red", "size": "S", "qty": 5})
    store.index("color")
    [record] = store.where("color", "red")
    assert record == {"id": 1, "color": "red", "size": "S", "qty": 5}


# ---------- integration: mixed operations ----------

def test_mixed_insert_delete_index_sequence():
    store = MultiIndex()
    store.insert({"id": 1, "tag": "a"})
    store.insert({"id": 2, "tag": "b"})
    store.index("tag")
    store.insert({"id": 3, "tag": "a"})
    store.delete(1)
    store.insert({"id": 4, "tag": "c"})
    assert len(store) == 3
    assert {r["id"] for r in store.where("tag", "a")} == {3}
    assert {r["id"] for r in store.where("tag", "b")} == {2}
    assert {r["id"] for r in store.where("tag", "c")} == {4}
    assert store.distinct("tag") == {"a", "b", "c"}
