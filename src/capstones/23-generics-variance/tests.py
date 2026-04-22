from __future__ import annotations

import pytest

from starter import Stack, LRUCache, Pipeline, SupportsLen, longest


# ========================================================================
# Stack[T]
# ========================================================================

def test_stack_starts_empty():
    s = Stack[int]()
    assert len(s) == 0


def test_stack_push_increments_length():
    s = Stack[int]()
    s.push(1)
    s.push(2)
    s.push(3)
    assert len(s) == 3


def test_stack_pop_is_lifo():
    s = Stack[int]()
    s.push(1)
    s.push(2)
    s.push(3)
    assert s.pop() == 3
    assert s.pop() == 2
    assert s.pop() == 1


def test_stack_peek_returns_top_without_removing():
    s = Stack[str]()
    s.push("a")
    s.push("b")
    assert s.peek() == "b"
    assert len(s) == 2
    assert s.peek() == "b"


def test_stack_pop_on_empty_raises():
    s = Stack[int]()
    with pytest.raises(IndexError):
        s.pop()


def test_stack_peek_on_empty_raises():
    s = Stack[int]()
    with pytest.raises(IndexError):
        s.peek()


def test_stack_generic_instance_is_plain_stack_class():
    # Parameterization is static-only; at runtime the class is still Stack.
    s_int = Stack[int]()
    s_str = Stack[str]()
    assert type(s_int) is Stack
    assert type(s_str) is Stack
    assert isinstance(s_int, Stack)


def test_stack_declares_one_type_parameter():
    # PEP 695 exposes type parameters at runtime via __type_params__.
    # Stack[T] should have exactly one type parameter.
    params = Stack.__type_params__
    assert len(params) == 1


def test_pipeline_declares_two_type_parameters():
    # Pipeline[In, Out] has exactly two type parameters.
    params = Pipeline.__type_params__
    assert len(params) == 2


def test_lrucache_declares_two_type_parameters():
    # LRUCache[K, V] has exactly two type parameters.
    params = LRUCache.__type_params__
    assert len(params) == 2


# ========================================================================
# LRUCache[K, V]
# ========================================================================

def test_lru_get_missing_returns_none():
    c = LRUCache[str, int](max_size=3)
    assert c.get("missing") is None


def test_lru_put_and_get_roundtrip():
    c = LRUCache[str, int](max_size=3)
    c.put("a", 1)
    c.put("b", 2)
    assert c.get("a") == 1
    assert c.get("b") == 2


def test_lru_len_tracks_entries():
    c = LRUCache[str, int](max_size=3)
    assert len(c) == 0
    c.put("a", 1)
    assert len(c) == 1
    c.put("b", 2)
    assert len(c) == 2


def test_lru_contains_does_not_reorder():
    # __contains__ should NOT mark a key as recently used.
    c = LRUCache[str, int](max_size=2)
    c.put("a", 1)
    c.put("b", 2)
    assert "a" in c             # should not reorder
    c.put("c", 3)               # evict LRU
    # 'a' should still be the LRU because __contains__ did not promote it.
    assert "a" not in c
    assert "b" in c
    assert "c" in c


def test_lru_put_evicts_oldest_when_over_max_size():
    c = LRUCache[str, int](max_size=2)
    c.put("a", 1)
    c.put("b", 2)
    c.put("c", 3)   # evicts "a"
    assert c.get("a") is None
    assert c.get("b") == 2
    assert c.get("c") == 3
    assert len(c) == 2


def test_lru_get_promotes_to_most_recent():
    c = LRUCache[str, int](max_size=2)
    c.put("a", 1)
    c.put("b", 2)
    c.get("a")       # promote "a"
    c.put("c", 3)    # should evict "b", not "a"
    assert c.get("a") == 1
    assert c.get("b") is None
    assert c.get("c") == 3


def test_lru_put_existing_key_updates_and_promotes():
    c = LRUCache[str, int](max_size=2)
    c.put("a", 1)
    c.put("b", 2)
    c.put("a", 99)    # update and promote
    c.put("c", 3)     # should evict "b"
    assert c.get("a") == 99
    assert c.get("b") is None
    assert c.get("c") == 3


def test_lru_put_existing_key_does_not_grow():
    c = LRUCache[str, int](max_size=3)
    c.put("a", 1)
    c.put("a", 2)
    c.put("a", 3)
    assert len(c) == 1


def test_lru_invalid_max_size_raises():
    with pytest.raises(ValueError):
        LRUCache[str, int](max_size=0)
    with pytest.raises(ValueError):
        LRUCache[str, int](max_size=-1)


def test_lru_int_keys_and_tuple_values():
    c = LRUCache[int, tuple[int, int]](max_size=2)
    c.put(1, (1, 1))
    c.put(2, (2, 2))
    assert c.get(1) == (1, 1)


# ========================================================================
# Pipeline[In, Out]
# ========================================================================

def test_pipeline_empty_is_identity():
    p = Pipeline[int, int]()
    assert p.run(42) == 42


def test_pipeline_single_then():
    p = Pipeline[int, int]().then(lambda n: n * 2)
    assert p.run(5) == 10


def test_pipeline_two_then_compose_left_to_right():
    p = (
        Pipeline[int, int]()
        .then(lambda n: n + 1)    # 5 -> 6
        .then(lambda n: n * 10)   # 6 -> 60
    )
    assert p.run(5) == 60


def test_pipeline_changes_output_type():
    # Input: str; first stage -> int (len); second stage -> bool (n > 3).
    p = (
        Pipeline[str, str]()
        .then(len)
        .then(lambda n: n > 3)
    )
    assert p.run("hello") is True
    assert p.run("hi") is False


def test_pipeline_then_returns_new_instance():
    # .then must not mutate the existing pipeline.
    base = Pipeline[int, int]()
    extended = base.then(lambda n: n + 1)
    assert base is not extended
    assert base.run(10) == 10          # base still identity
    assert extended.run(10) == 11      # extended has the stage


def test_pipeline_branch_independence():
    # Two independent extensions off the same base must not interfere.
    base = Pipeline[int, int]().then(lambda n: n + 1)
    branch_a = base.then(lambda n: n * 2)
    branch_b = base.then(lambda n: n * 100)
    assert branch_a.run(5) == 12      # (5+1)*2
    assert branch_b.run(5) == 600     # (5+1)*100
    assert base.run(5) == 6


def test_pipeline_long_chain():
    p = Pipeline[int, int]()
    for _ in range(10):
        p = p.then(lambda n: n + 1)
    assert p.run(0) == 10


# ========================================================================
# SupportsLen and longest
# ========================================================================

def test_supports_len_isinstance_on_list():
    assert isinstance([1, 2, 3], SupportsLen)


def test_supports_len_isinstance_on_string():
    assert isinstance("hello", SupportsLen)


def test_supports_len_isinstance_on_dict():
    assert isinstance({"a": 1}, SupportsLen)


def test_supports_len_isinstance_on_int_is_false():
    assert not isinstance(42, SupportsLen)


def test_supports_len_matches_custom_class_without_inheritance():
    class MyBag:
        def __len__(self):
            return 5
    # Structural match — MyBag does NOT inherit from SupportsLen.
    assert isinstance(MyBag(), SupportsLen)


def test_longest_of_strings():
    assert longest(["hi", "hello", "hey"]) == "hello"


def test_longest_of_lists():
    result = longest([[1], [1, 2, 3], [1, 2]])
    assert result == [1, 2, 3]


def test_longest_tie_returns_first():
    assert longest(["abc", "def", "ghi"]) == "abc"


def test_longest_single_element():
    assert longest(["only"]) == "only"


def test_longest_empty_raises():
    with pytest.raises(ValueError):
        longest([])


def test_longest_accepts_any_iterable_not_only_list():
    # Generator — an Iterable, not a list.
    def gen():
        yield "a"
        yield "bbb"
        yield "cc"
    assert longest(gen()) == "bbb"
