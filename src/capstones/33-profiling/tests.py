"""
Tests for the module 33 profiling capstone.

These tests check:
  - `fast.analyze` is correct on handwritten fixtures.
  - `fast.analyze` produces identical output to `slow.analyze` on the
    generated fixtures (small, medium, large).
  - Specific bottleneck fixes: dedup and tag-counting both scale roughly
    linearly, not quadratically.
  - `fast.analyze` is at least 5x faster than `slow.analyze` on a medium
    input.

Do not modify this file.
"""
from __future__ import annotations

import json
import os
import random
import tempfile
import time

from slow import analyze as slow_analyze
from fast import analyze as fast_analyze


# ---------- Fixture generation (shared across tests) ----------

_FIXTURE_DIR = tempfile.mkdtemp(prefix="mod33_fixtures_")
_RAND = random.Random(1234)
_CATEGORIES = ["red", "green", "blue", "yellow", "purple"]
_TAGS = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta"]


def _make_fixture(name: str, n_records: int, dup_rate: float = 0.3) -> str:
    """
    Build a JSONL fixture of n_records lines. `dup_rate` fraction of ids
    are duplicates of an earlier record (to exercise dedup).
    """
    path = os.path.join(_FIXTURE_DIR, f"{name}.jsonl")
    ids: list[str] = []
    rng = random.Random(hash(name) & 0xFFFFFFFF)
    with open(path, "w", encoding="utf-8") as f:
        for i in range(n_records):
            if ids and rng.random() < dup_rate:
                rec_id = rng.choice(ids)
            else:
                rec_id = f"id-{i}"
                ids.append(rec_id)
            rec = {
                "id": rec_id,
                "category": rng.choice(_CATEGORIES),
                "value": round(rng.uniform(0, 100), 2),
                "tags": rng.sample(_TAGS, rng.randint(0, 3)),
            }
            f.write(json.dumps(rec) + "\n")
    return path


SMALL_PATH = _make_fixture("small", 200)
MEDIUM_PATH = _make_fixture("medium", 2000)
LARGE_PATH = _make_fixture("large", 4000)


def _write_tmp_jsonl(records: list[dict]) -> str:
    fd, path = tempfile.mkstemp(suffix=".jsonl", dir=_FIXTURE_DIR)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec) + "\n")
    return path


# ---------- Correctness: return shape ----------

def test_returns_dict():
    out = fast_analyze(SMALL_PATH)
    assert isinstance(out, dict)


def test_has_three_top_level_keys():
    out = fast_analyze(SMALL_PATH)
    assert set(out.keys()) == {"by_category", "unique_count", "tag_counts"}


def test_by_category_is_dict():
    out = fast_analyze(SMALL_PATH)
    assert isinstance(out["by_category"], dict)


def test_tag_counts_is_dict():
    out = fast_analyze(SMALL_PATH)
    assert isinstance(out["tag_counts"], dict)


def test_unique_count_is_int():
    out = fast_analyze(SMALL_PATH)
    assert isinstance(out["unique_count"], int)


# ---------- Correctness: handwritten fixtures ----------

def test_single_record():
    path = _write_tmp_jsonl([
        {"id": "a", "category": "red", "value": 10.0, "tags": ["x", "y"]},
    ])
    out = fast_analyze(path)
    assert out["unique_count"] == 1
    assert out["by_category"] == {"red": {"count": 1, "total": 10.0}}
    assert out["tag_counts"] == {"x": 1, "y": 1}


def test_dedup_keeps_first():
    path = _write_tmp_jsonl([
        {"id": "a", "category": "red", "value": 10.0, "tags": []},
        {"id": "a", "category": "green", "value": 999.0, "tags": []},
        {"id": "b", "category": "red", "value": 5.0, "tags": []},
    ])
    out = fast_analyze(path)
    assert out["unique_count"] == 2
    # The duplicate "a" was in red with value 10.0; the green/999 line
    # must NOT contribute.
    assert out["by_category"] == {
        "red": {"count": 2, "total": 15.0},
    }


def test_tag_counts_across_records():
    path = _write_tmp_jsonl([
        {"id": "1", "category": "red", "value": 1.0, "tags": ["a", "b"]},
        {"id": "2", "category": "red", "value": 2.0, "tags": ["a"]},
        {"id": "3", "category": "red", "value": 3.0, "tags": ["b", "c"]},
    ])
    out = fast_analyze(path)
    assert out["tag_counts"] == {"a": 2, "b": 2, "c": 1}


def test_empty_file():
    path = _write_tmp_jsonl([])
    out = fast_analyze(path)
    assert out == {"by_category": {}, "unique_count": 0, "tag_counts": {}}


def test_blank_lines_are_skipped():
    # Write a mix of blank and real lines
    path = os.path.join(_FIXTURE_DIR, "blanks.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n")
        f.write(json.dumps({"id": "a", "category": "red", "value": 1.0, "tags": []}) + "\n")
        f.write("\n")
        f.write(json.dumps({"id": "b", "category": "red", "value": 2.0, "tags": []}) + "\n")
    out = fast_analyze(path)
    assert out["unique_count"] == 2


def test_multiple_categories():
    path = _write_tmp_jsonl([
        {"id": "1", "category": "red", "value": 10.0, "tags": []},
        {"id": "2", "category": "blue", "value": 20.0, "tags": []},
        {"id": "3", "category": "red", "value": 30.0, "tags": []},
        {"id": "4", "category": "blue", "value": 40.0, "tags": []},
        {"id": "5", "category": "green", "value": 50.0, "tags": []},
    ])
    out = fast_analyze(path)
    assert out["by_category"]["red"] == {"count": 2, "total": 40.0}
    assert out["by_category"]["blue"] == {"count": 2, "total": 60.0}
    assert out["by_category"]["green"] == {"count": 1, "total": 50.0}


def test_records_with_no_tags_key():
    # `slow.py` uses `.get("tags", [])`. `fast.py` must handle missing tags.
    path = _write_tmp_jsonl([
        {"id": "1", "category": "red", "value": 1.0},
        {"id": "2", "category": "red", "value": 2.0, "tags": ["x"]},
    ])
    out = fast_analyze(path)
    assert out["unique_count"] == 2
    assert out["tag_counts"] == {"x": 1}


def test_numeric_values_floats_and_ints():
    path = _write_tmp_jsonl([
        {"id": "1", "category": "red", "value": 10, "tags": []},
        {"id": "2", "category": "red", "value": 2.5, "tags": []},
    ])
    out = fast_analyze(path)
    assert out["by_category"]["red"]["count"] == 2
    assert abs(out["by_category"]["red"]["total"] - 12.5) < 1e-9


def test_preserves_first_seen_category_order():
    path = _write_tmp_jsonl([
        {"id": "1", "category": "zebra", "value": 1.0, "tags": []},
        {"id": "2", "category": "apple", "value": 2.0, "tags": []},
        {"id": "3", "category": "zebra", "value": 3.0, "tags": []},
    ])
    out = fast_analyze(path)
    # slow.py iterates categories in first-seen order; fast.py should match.
    assert list(out["by_category"].keys()) == ["zebra", "apple"]


def test_category_total_is_numeric():
    path = _write_tmp_jsonl([
        {"id": "1", "category": "red", "value": 1.5, "tags": []},
    ])
    out = fast_analyze(path)
    total = out["by_category"]["red"]["total"]
    assert isinstance(total, (int, float))


def test_dedup_later_duplicates_do_not_contribute_to_tags():
    path = _write_tmp_jsonl([
        {"id": "a", "category": "red", "value": 1.0, "tags": ["keep"]},
        {"id": "a", "category": "red", "value": 1.0, "tags": ["drop"]},
    ])
    out = fast_analyze(path)
    # Only the first record counts; "drop" must not appear.
    assert out["tag_counts"] == {"keep": 1}


def test_many_duplicates_of_one_id():
    path = _write_tmp_jsonl([
        {"id": "same", "category": "red", "value": 1.0, "tags": ["x"]}
        for _ in range(50)
    ])
    out = fast_analyze(path)
    assert out["unique_count"] == 1
    assert out["by_category"] == {"red": {"count": 1, "total": 1.0}}
    assert out["tag_counts"] == {"x": 1}


# ---------- Parity with slow.py on generated fixtures ----------

def test_matches_slow_on_small():
    assert fast_analyze(SMALL_PATH) == slow_analyze(SMALL_PATH)


def test_matches_slow_on_medium():
    assert fast_analyze(MEDIUM_PATH) == slow_analyze(MEDIUM_PATH)


def test_matches_slow_unique_count_on_large():
    # Split out just the count because the large fixture is the most likely
    # to hit a dedup edge case.
    assert fast_analyze(LARGE_PATH)["unique_count"] == slow_analyze(LARGE_PATH)["unique_count"]


def test_matches_slow_by_category_on_large():
    assert fast_analyze(LARGE_PATH)["by_category"] == slow_analyze(LARGE_PATH)["by_category"]


def test_matches_slow_tag_counts_on_large():
    assert fast_analyze(LARGE_PATH)["tag_counts"] == slow_analyze(LARGE_PATH)["tag_counts"]


# ---------- Timing helper ----------

def _time(fn, path, repeat=3):
    """Return the minimum wall-clock time (seconds) over `repeat` runs."""
    best = float("inf")
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn(path)
        t = time.perf_counter() - t0
        if t < best:
            best = t
    return best


# ---------- Bottleneck-specific scaling tests ----------

def test_dedup_scales_roughly_linearly():
    """
    Quadratic dedup would make LARGE (~20x records) take ~400x as long as
    SMALL. A linear implementation takes ~20x. We allow up to 50x slack
    for noise and constant factors; quadratic will blow past it.
    """
    small_t = _time(fast_analyze, SMALL_PATH, repeat=3)
    large_t = _time(fast_analyze, LARGE_PATH, repeat=3)

    size_ratio = 4000 / 200  # == 20x
    time_ratio = large_t / max(small_t, 1e-6)
    # Linear would give ~20; quadratic would give ~400. Gate at 20 * 2.5 = 50.
    assert time_ratio < size_ratio * 2.5, (
        f"fast.analyze looks superlinear: small={small_t:.4f}s, "
        f"large={large_t:.4f}s, ratio={time_ratio:.1f}x (size ratio {size_ratio}x)"
    )


def test_tag_counting_scales_roughly_linearly():
    """
    The same scaling check but with many distinct tags. We build two fixtures
    differing only in size and check the time ratio.
    """
    small_records = [
        {"id": f"id-{i}", "category": "red", "value": 1.0,
         "tags": [f"t-{j}" for j in range(3)]}
        for i in range(300)
    ]
    large_records = [
        {"id": f"id-{i}", "category": "red", "value": 1.0,
         "tags": [f"t-{j}" for j in range(3)]}
        for i in range(3000)
    ]
    small_path = _write_tmp_jsonl(small_records)
    large_path = _write_tmp_jsonl(large_records)

    small_t = _time(fast_analyze, small_path, repeat=3)
    large_t = _time(fast_analyze, large_path, repeat=3)

    size_ratio = 10
    time_ratio = large_t / max(small_t, 1e-6)
    assert time_ratio < size_ratio * 3, (
        f"tag counting looks superlinear: small={small_t:.4f}s, "
        f"large={large_t:.4f}s, ratio={time_ratio:.1f}x"
    )


# ---------- Overall speedup ----------

def test_fast_is_at_least_5x_faster_on_medium():
    slow_t = _time(slow_analyze, MEDIUM_PATH, repeat=3)
    fast_t = _time(fast_analyze, MEDIUM_PATH, repeat=3)

    # Guard against timing noise on absurdly fast runs.
    if slow_t < 0.05:
        # slow is already trivially fast on this machine; just check fast
        # is at least not slower.
        assert fast_t <= slow_t * 2
        return

    speedup = slow_t / max(fast_t, 1e-6)
    assert speedup >= 5.0, (
        f"fast is only {speedup:.1f}x faster than slow "
        f"(slow={slow_t:.3f}s, fast={fast_t:.3f}s). Target is 5x."
    )


def test_fast_beats_slow_on_large():
    slow_t = _time(slow_analyze, LARGE_PATH, repeat=2)
    fast_t = _time(fast_analyze, LARGE_PATH, repeat=2)
    # On the larger fixture the quadratic factors should widen the gap.
    assert fast_t < slow_t, f"fast={fast_t:.3f}s vs slow={slow_t:.3f}s"
