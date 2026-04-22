from __future__ import annotations


def longest_common_subsequence(s1: str, s2: str) -> str:
    """Return one valid longest common subsequence of `s1` and `s2`.

    If multiple LCS strings of the same (maximum) length exist, any one of
    them is acceptable — as long as it is a subsequence of both inputs and
    has the correct length. Return the empty string when either input is
    empty.
    """
    raise NotImplementedError


def edit_distance(s1: str, s2: str) -> int:
    """Return the Levenshtein distance between `s1` and `s2`.

    That is, the minimum number of single-character insertions, deletions,
    and substitutions needed to transform one into the other.
    """
    raise NotImplementedError


def coin_change_min(coins: list[int], amount: int) -> int | None:
    """Return the minimum number of coins needed to make `amount`, or None
    if it cannot be made from the given denominations. Each coin may be
    used unlimited times. All coins are positive; `amount` is non-negative.

    `coin_change_min([1, 3, 4], 6)` returns 2 (3 + 3).
    `coin_change_min([2], 3)` returns None.
    `coin_change_min([5, 10], 0)` returns 0.
    """
    raise NotImplementedError


def coin_change_count(coins: list[int], amount: int) -> int:
    """Return the number of distinct combinations (unordered multisets) of
    the given coins that sum to `amount`. Each coin may be used unlimited
    times.

    `coin_change_count([1, 2, 5], 5)` returns 4:
        (5), (2+2+1), (2+1+1+1), (1+1+1+1+1).
    `coin_change_count([2, 4], 3)` returns 0.
    `coin_change_count(anything, 0)` returns 1 (the empty combination).
    """
    raise NotImplementedError


def longest_increasing_subsequence(xs: list[int]) -> list[int]:
    """Return one valid longest strictly-increasing subsequence of `xs`.

    Elements must appear in their original relative order and be strictly
    increasing. If multiple LIS sequences of the same length exist, any
    one is acceptable. Return [] for empty input.
    """
    raise NotImplementedError


def max_subarray(xs: list[int]) -> tuple[int, int, int]:
    """Return (best_sum, start_index, end_index) for the contiguous subarray
    of `xs` with the largest sum. `end_index` is inclusive, so the subarray
    is `xs[start_index : end_index + 1]`.

    For all-negative arrays, returns the single least-negative element as a
    length-1 subarray. `xs` is guaranteed non-empty.
    """
    raise NotImplementedError


def knapsack_01(items: list[tuple[int, int]], capacity: int) -> tuple[int, list[int]]:
    """Solve 0-1 knapsack: choose a subset of items whose total weight does
    not exceed `capacity` and whose total value is maximized. Each item may
    be taken at most once.

    `items` is a list of `(value, weight)` tuples, both non-negative ints.
    Returns `(best_value, indices_chosen)` where `indices_chosen` is a list
    of original indices into `items` (any valid optimal subset is fine).
    """
    raise NotImplementedError
