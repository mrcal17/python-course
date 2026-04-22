# Module 4 Capstone: `MultiIndex`

## Goal

Build `MultiIndex`, a small in-memory store for records (plain dicts with an `id` field) that supports fast lookup by id *and* by arbitrary indexed fields. Under the hood it's just a couple of dicts and some sets — but the result behaves like a miniature key-value database with secondary indexes. By the end you will see how the dict/set primitives in this module compose into something genuinely useful.

## Why it matters

"Fast lookup by multiple fields" is a problem that comes up constantly — user sessions keyed by both user-id and session-token, inventory keyed by both SKU and supplier, log events searchable by both timestamp and source. The naive solution is to scan the whole collection every time you want to look up by a new field: O(N) per query, embarrassing for anything nontrivial. The standard solution is a **reverse index**: another dict that maps *values* of the field back to the set of ids that have that value. Building and maintaining reverse indexes is exactly the kind of bookkeeping that dicts and sets exist to make painless.

This capstone is also a good exercise in *consistency*: when you `insert`, `delete`, or mutate a record, every affected index has to stay in sync. Getting that right teaches you to think about data structures as *invariants* — a statement like "for every id in `_records`, every indexed field's value lives in `_indexes[field][value]`" that your methods preserve, together, across every operation.

## Required API

Implement the following on `MultiIndex`:

- `__init__()` — start empty. No indexes, no records.
- `insert(record: dict)` — `record` must be a dict containing an `'id'` field (any hashable value). Stores the record. Raises `ValueError` if a record with that id already exists, or if `'id'` is missing. Updates every existing index to include the new record.
- `get(id) -> dict` — O(1) retrieval by id. Raises `KeyError` if not found.
- `index(field: str)` — declare `field` as an indexed field. Builds the reverse index from all currently stored records (records without that field are simply not included in this index). Subsequent `insert` and `delete` calls maintain it. Calling `index` on an already-indexed field is a no-op.
- `where(field: str, value) -> list[dict]` — return all records where `record.get(field) == value`. Must be O(1) in the number of matches when `field` is indexed. Raises `KeyError` if `field` is not an indexed field.
- `distinct(field: str) -> set` — return the set of all distinct values for `field` across all records. Does *not* require `field` to be indexed (but can use the index if available as an optimization). Records missing the field are skipped.
- `delete(id)` — remove the record by id and update every index. Raises `KeyError` if id not found.
- `__len__()` — number of records stored.
- `__contains__(id)` — `id in store` returns `True` iff a record with that id exists.
- `__iter__()` — yields each record (the full dict) in insertion order.

## Rules

- Python 3.12+.
- Standard library only.
- All tests in `tests.py` must pass.
- Do not modify `tests.py`.
- Records are plain dicts. You may assume the caller will not mutate a record's `'id'` field after insertion. You may copy records defensively on insert if you want, but the tests do not require it.

## How to run

From this capstone directory:

```
python -m pytest tests.py -v
```

Or run it in Pyodide through the course runner (which discovers top-level `def test_*` functions in `tests.py`).

## Hints

Try the exercise first. Peek only when stuck.

<details>
<summary>Hint 1 — the two core data structures</summary>

You want two attributes:

- `self._records: dict[Any, dict]` — maps each record id to the record. Gives you O(1) `get(id)` and O(1) `__contains__`. Since Python 3.7 dicts preserve insertion order, iterating this dict's values gives you records in insertion order.
- `self._indexes: dict[str, dict[Any, set]]` — maps each indexed field name to a reverse-index dict, which in turn maps each field value to the *set of ids* that have that value.

So to answer `where("color", "red")`, you look up `self._indexes["color"]["red"]` to get a set of ids, then map each id through `self._records` to get the records.

</details>

<details>
<summary>Hint 2 — maintaining indexes on insert</summary>

When `insert(record)` runs, for each indexed field `f`:

```
if f in record:
    self._indexes[f].setdefault(record[f], set()).add(record["id"])
```

`setdefault` is the right call here: if this is the first record with this value for `f`, create an empty set and add the id; otherwise add to the existing set. `defaultdict(set)` is another valid option — either works.

</details>

<details>
<summary>Hint 3 — maintaining indexes on delete</summary>

`delete(id)` needs to walk every indexed field on the record being deleted and pull the id out of the corresponding value's bucket. You have two decisions:

1. After removing the id, is the bucket empty? If so, do you delete the empty-set entry from the index, or leave an empty set there? Leaving it gives subtly different `distinct` behavior. The test suite expects you to clean up empty buckets so `distinct` doesn't report values with zero records. A one-liner: `if not s: del self._indexes[field][value]`.
2. What if a record doesn't have the indexed field at all? Then it's not in any bucket for that field, and there's nothing to pull out. Guard with `if field in record`.

</details>

<details>
<summary>Hint 4 — `index()` called after inserts already happened</summary>

`index(field)` must work whether called before the first insert or after thousands of inserts. The general approach: if the field is already indexed, return immediately. Otherwise create a fresh reverse-index dict for it, then iterate every stored record and populate the index from scratch — the same `setdefault`-and-add logic as `insert`. That's O(N) for the one-time build; subsequent `insert`s stay O(1).

</details>

<details>
<summary>Hint 5 — `distinct` without requiring an index</summary>

Two implementations:

```python
def distinct(self, field):
    if field in self._indexes:
        return set(self._indexes[field])  # the keys *are* the distinct values
    return {r[field] for r in self._records.values() if field in r}
```

The first branch is O(1) in the number of distinct values because the index already has them as keys. The fallback is a set comprehension over all records — O(N). Either would pass the tests; the optimized branch is a nice touch that rewards building the index.

</details>

## Reference

See the lecture for concept refreshers: `../lecture.mdx`
