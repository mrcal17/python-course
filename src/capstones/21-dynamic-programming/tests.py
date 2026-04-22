from __future__ import annotations

from starter import (
    coin_change_count,
    coin_change_min,
    edit_distance,
    knapsack_01,
    longest_common_subsequence,
    longest_increasing_subsequence,
    max_subarray,
)


# ---------- helpers ----------

def _is_subsequence(needle: str, haystack: str) -> bool:
    it = iter(haystack)
    return all(ch in it for ch in needle)


def _is_int_subsequence(needle: list[int], haystack: list[int]) -> bool:
    it = iter(haystack)
    return all(x in it for x in needle)


# ---------- longest_common_subsequence ----------

def test_lcs_classic_length_and_validity():
    # One valid LCS of "ABCBDAB" and "BDCAB" has length 4 (e.g. "BCAB" or "BDAB").
    result = longest_common_subsequence("ABCBDAB", "BDCAB")
    assert len(result) == 4
    assert _is_subsequence(result, "ABCBDAB")
    assert _is_subsequence(result, "BDCAB")


def test_lcs_identical_strings():
    assert longest_common_subsequence("hello", "hello") == "hello"


def test_lcs_disjoint_strings():
    assert longest_common_subsequence("abc", "xyz") == ""


def test_lcs_one_empty_string():
    assert longest_common_subsequence("", "abc") == ""
    assert longest_common_subsequence("abc", "") == ""


# ---------- edit_distance ----------

def test_edit_distance_kitten_sitting():
    assert edit_distance("kitten", "sitting") == 3


def test_edit_distance_identical():
    assert edit_distance("same", "same") == 0


def test_edit_distance_empty_to_nonempty():
    assert edit_distance("", "abc") == 3
    assert edit_distance("abc", "") == 3


def test_edit_distance_single_substitution():
    assert edit_distance("cat", "bat") == 1


def test_edit_distance_mixed_edits():
    # "sunday" -> "saturday": insert 'a', insert 't', substitute 'n' -> 'r'  = 3
    assert edit_distance("sunday", "saturday") == 3


# ---------- coin_change_min ----------

def test_coin_change_min_simple():
    assert coin_change_min([1, 3, 4], 6) == 2


def test_coin_change_min_impossible():
    assert coin_change_min([2], 3) is None


def test_coin_change_min_amount_zero():
    assert coin_change_min([5, 10], 0) == 0


def test_coin_change_min_single_denomination():
    assert coin_change_min([5], 25) == 5


# ---------- coin_change_count ----------

def test_coin_change_count_classic():
    # Ways to make 5 from {1, 2, 5}: (5), (2+2+1), (2+1+1+1), (1+1+1+1+1) = 4
    assert coin_change_count([1, 2, 5], 5) == 4


def test_coin_change_count_amount_zero():
    # One way: take no coins.
    assert coin_change_count([1, 2, 5], 0) == 1


def test_coin_change_count_impossible():
    assert coin_change_count([2, 4], 3) == 0


def test_coin_change_count_two_coins():
    # Ways to make 3 from {1, 2}: (1+1+1), (1+2) = 2
    assert coin_change_count([1, 2], 3) == 2


# ---------- longest_increasing_subsequence ----------

def test_lis_classic_length_and_validity():
    xs = [10, 9, 2, 5, 3, 7, 101, 18]
    result = longest_increasing_subsequence(xs)
    assert len(result) == 4
    # Strictly increasing:
    assert all(result[i] < result[i + 1] for i in range(len(result) - 1))
    # Subsequence of xs:
    assert _is_int_subsequence(result, xs)


def test_lis_strictly_increasing_input():
    assert longest_increasing_subsequence([1, 2, 3, 4, 5]) == [1, 2, 3, 4, 5]


def test_lis_strictly_decreasing_input():
    result = longest_increasing_subsequence([5, 4, 3, 2, 1])
    assert len(result) == 1
    assert result[0] in {1, 2, 3, 4, 5}


def test_lis_empty_input():
    assert longest_increasing_subsequence([]) == []


def test_lis_single_element():
    assert longest_increasing_subsequence([42]) == [42]


def test_lis_duplicates_not_increasing():
    # Strictly increasing, so duplicates do not extend the sequence.
    result = longest_increasing_subsequence([7, 7, 7, 7])
    assert len(result) == 1
    assert result[0] == 7


# ---------- max_subarray ----------

def test_max_subarray_classic():
    xs = [-2, 1, -3, 4, -1, 2, 1, -5, 4]
    total, start, end = max_subarray(xs)
    assert total == 6
    # The slice the caller says is best should in fact sum to `total`.
    assert sum(xs[start : end + 1]) == total
    # Expected optimal slice is [4, -1, 2, 1], indices 3..6.
    assert xs[start : end + 1] == [4, -1, 2, 1]


def test_max_subarray_all_negative():
    xs = [-3, -1, -2]
    total, start, end = max_subarray(xs)
    assert total == -1
    assert sum(xs[start : end + 1]) == total
    assert xs[start : end + 1] == [-1]


def test_max_subarray_single_element():
    total, start, end = max_subarray([5])
    assert (total, start, end) == (5, 0, 0)


def test_max_subarray_all_positive():
    xs = [1, 2, 3, 4]
    total, start, end = max_subarray(xs)
    assert total == 10
    assert (start, end) == (0, 3)


# ---------- knapsack_01 ----------

def test_knapsack_01_single_item_fits():
    total, indices = knapsack_01([(10, 5)], 5)
    assert total == 10
    assert indices == [0]


def test_knapsack_01_single_item_doesnt_fit():
    total, indices = knapsack_01([(10, 5)], 4)
    assert total == 0
    assert indices == []


def test_knapsack_01_classic_case():
    items = [(60, 10), (100, 20), (50, 30)]
    capacity = 50
    total, indices = knapsack_01(items, capacity)
    assert total == 160
    # Indices chosen must be valid, non-duplicated, within weight, summing to total value.
    assert len(indices) == len(set(indices))
    assert all(0 <= i < len(items) for i in indices)
    assert sum(items[i][1] for i in indices) <= capacity
    assert sum(items[i][0] for i in indices) == total


def test_knapsack_01_each_item_once_only():
    # With capacity 6 and only one item (value=5, weight=3), 0-1 knapsack takes
    # it once for value 5. (Unbounded would take it twice for value 10.)
    total, indices = knapsack_01([(5, 3)], 6)
    assert total == 5
    assert indices == [0]


def test_knapsack_01_zero_capacity():
    total, indices = knapsack_01([(10, 5), (20, 3)], 0)
    assert total == 0
    assert indices == []


def test_knapsack_01_empty_items():
    total, indices = knapsack_01([], 10)
    assert total == 0
    assert indices == []


def test_knapsack_01_indices_consistency():
    items = [(1, 1), (4, 3), (5, 4), (7, 5)]
    capacity = 7
    total, indices = knapsack_01(items, capacity)
    # Known optimum: take items 1 and 2 => value 9, weight 7. Or items 0 and 3 => 8.
    # Best is 9.
    assert total == 9
    assert len(indices) == len(set(indices))
    assert sum(items[i][1] for i in indices) <= capacity
    assert sum(items[i][0] for i in indices) == total
