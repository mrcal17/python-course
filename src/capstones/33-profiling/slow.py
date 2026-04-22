"""
slow.py — deliberately-slow reference implementation.

You are not allowed to modify this file. Your job is to write `fast.py`
with the same public API (`analyze(path) -> dict`) that produces
identical results and runs at least 5x faster on the fixtures.

This implementation is correct but has several independent performance
bugs. Finding them is the exercise.
"""
from __future__ import annotations

import json
import re


def analyze(path: str) -> dict:
    # --- Pass 1: read the file, parse every line, keep only first-seen ids. ---
    # 'list-as-set' dedup: O(n^2) because `seen_ids` is a list and 'in' on a
    # list is a linear scan. Also: the file is read once per pass, and we
    # have more than one pass.
    seen_ids: list[str] = []
    kept_records: list[dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            # The regex is recompiled on every record. This is a `re.compile`
            # hotspot waiting to happen.
            id_pattern = re.compile(r'"id"\s*:\s*"([^"]+)"')
            m = id_pattern.search(line)
            if m is None:
                # Malformed line; skip.
                continue
            rec_id = m.group(1)
            # Parse the whole record with json.loads — but AFTER we already
            # extracted the id with a regex. Double-parsing the same line.
            rec = json.loads(line)
            if rec_id in seen_ids:  # O(n): quadratic dedup.
                continue
            seen_ids.append(rec_id)
            kept_records.append(rec)

    # --- Pass 2: compute by_category rollup. ---
    # This pass walks kept_records category-by-category, re-filtering the
    # whole list for each category it encounters. Classic O(n * k) when a
    # single O(n) pass would do.
    category_list: list[str] = []
    for rec in kept_records:
        cat = rec["category"]
        if cat not in category_list:
            category_list.append(cat)

    by_category: dict = {}
    for cat in category_list:
        total = 0.0
        count = 0
        for rec in kept_records:
            if rec["category"] == cat:
                count += 1
                total += rec["value"]
        by_category[cat] = {"count": count, "total": total}

    # --- Pass 3: count tags across kept records. ---
    # The inner membership check on `tag_list` makes this quadratic in the
    # number of distinct tags too.
    tag_list: list[str] = []
    tag_counts: dict = {}
    for rec in kept_records:
        for tag in rec.get("tags", []):
            if tag not in tag_list:
                tag_list.append(tag)
                tag_counts[tag] = 0
            tag_counts[tag] += 1

    return {
        "by_category": by_category,
        "unique_count": len(kept_records),
        "tag_counts": tag_counts,
    }
