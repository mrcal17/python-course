from __future__ import annotations

from starter import RingBuffer


# ---------- Construction ----------

def test_construction_zero_length():
    rb = RingBuffer(3)
    assert len(rb) == 0


def test_construction_accepts_positive_capacity():
    rb = RingBuffer(1)
    assert len(rb) == 0


def test_construction_rejects_zero_capacity():
    raised = False
    try:
        RingBuffer(0)
    except ValueError:
        raised = True
    assert raised


def test_construction_rejects_negative_capacity():
    raised = False
    try:
        RingBuffer(-5)
    except ValueError:
        raised = True
    assert raised


# ---------- push_back and len ----------

def test_push_back_increments_len():
    rb = RingBuffer(3)
    rb.push_back(1)
    assert len(rb) == 1
    rb.push_back(2)
    assert len(rb) == 2


def test_push_back_fills_to_capacity():
    rb = RingBuffer(3)
    for x in [1, 2, 3]:
        rb.push_back(x)
    assert len(rb) == 3
    assert list(rb) == [1, 2, 3]


def test_push_back_overwrites_oldest_when_full():
    rb = RingBuffer(3)
    for x in [1, 2, 3, 4, 5]:
        rb.push_back(x)
    assert len(rb) == 3
    assert list(rb) == [3, 4, 5]


# ---------- push_front ----------

def test_push_front_on_empty():
    rb = RingBuffer(3)
    rb.push_front(42)
    assert list(rb) == [42]


def test_push_front_prepends_to_logical_order():
    rb = RingBuffer(4)
    rb.push_back(2)
    rb.push_back(3)
    rb.push_front(1)
    assert list(rb) == [1, 2, 3]


def test_push_front_overwrites_newest_when_full():
    rb = RingBuffer(3)
    for x in [1, 2, 3]:
        rb.push_back(x)
    rb.push_front(0)
    assert list(rb) == [0, 1, 2]


# ---------- pop_back / pop_front ----------

def test_pop_back_returns_newest():
    rb = RingBuffer(3)
    for x in [1, 2, 3]:
        rb.push_back(x)
    assert rb.pop_back() == 3
    assert list(rb) == [1, 2]


def test_pop_front_returns_oldest():
    rb = RingBuffer(3)
    for x in [1, 2, 3]:
        rb.push_back(x)
    assert rb.pop_front() == 1
    assert list(rb) == [2, 3]


def test_pop_back_on_empty_raises():
    rb = RingBuffer(3)
    raised = False
    try:
        rb.pop_back()
    except IndexError:
        raised = True
    assert raised


def test_pop_front_on_empty_raises():
    rb = RingBuffer(3)
    raised = False
    try:
        rb.pop_front()
    except IndexError:
        raised = True
    assert raised


def test_pop_back_shrinks_len():
    rb = RingBuffer(3)
    rb.push_back(1)
    rb.push_back(2)
    rb.pop_back()
    assert len(rb) == 1


# ---------- Indexing ----------

def test_getitem_positive_index():
    rb = RingBuffer(3)
    for x in [10, 20, 30]:
        rb.push_back(x)
    assert rb[0] == 10
    assert rb[1] == 20
    assert rb[2] == 30


def test_getitem_negative_index():
    rb = RingBuffer(3)
    for x in [10, 20, 30]:
        rb.push_back(x)
    assert rb[-1] == 30
    assert rb[-2] == 20
    assert rb[-3] == 10


def test_getitem_out_of_range_raises():
    rb = RingBuffer(3)
    rb.push_back(1)
    raised_high = False
    try:
        rb[5]
    except IndexError:
        raised_high = True
    raised_low = False
    try:
        rb[-2]
    except IndexError:
        raised_low = True
    assert raised_high and raised_low


def test_getitem_after_wrapping():
    rb = RingBuffer(3)
    for x in [1, 2, 3, 4, 5]:
        rb.push_back(x)
    assert rb[0] == 3
    assert rb[1] == 4
    assert rb[2] == 5
    assert rb[-1] == 5


# ---------- Iteration ----------

def test_iter_yields_in_logical_order():
    rb = RingBuffer(4)
    for x in [1, 2, 3, 4]:
        rb.push_back(x)
    assert list(rb) == [1, 2, 3, 4]


def test_iter_after_wrapping_yields_in_logical_order():
    rb = RingBuffer(3)
    for x in [1, 2, 3, 4, 5, 6]:
        rb.push_back(x)
    assert list(rb) == [4, 5, 6]


def test_iter_empty_is_empty():
    rb = RingBuffer(3)
    assert list(rb) == []


def test_iter_twice_independent():
    rb = RingBuffer(3)
    for x in [1, 2, 3]:
        rb.push_back(x)
    assert list(rb) == [1, 2, 3]
    assert list(rb) == [1, 2, 3]


# ---------- Bool / truthiness ----------

def test_bool_empty_is_false():
    rb = RingBuffer(3)
    assert bool(rb) is False


def test_bool_nonempty_is_true():
    rb = RingBuffer(3)
    rb.push_back(1)
    assert bool(rb) is True


# ---------- repr ----------

def test_repr_starts_with_class_name():
    rb = RingBuffer(3)
    rb.push_back(1)
    assert repr(rb).startswith("RingBuffer")


def test_repr_roundtrips():
    rb = RingBuffer(4)
    for x in [2, 3, 4, 5]:
        rb.push_back(x)
    reconstructed = eval(repr(rb), {"RingBuffer": RingBuffer})
    assert list(reconstructed) == list(rb)
    assert len(reconstructed) == len(rb)


def test_repr_roundtrips_empty():
    rb = RingBuffer(3)
    reconstructed = eval(repr(rb), {"RingBuffer": RingBuffer})
    assert list(reconstructed) == []


# ---------- Integration with built-ins ----------

def test_sum_over_buffer():
    rb = RingBuffer(4)
    for x in [1, 2, 3, 4]:
        rb.push_back(x)
    assert sum(rb) == 10


def test_list_conversion_equals_iter():
    rb = RingBuffer(3)
    for x in [7, 8, 9]:
        rb.push_back(x)
    assert list(rb) == [7, 8, 9]


def test_membership_via_in():
    rb = RingBuffer(3)
    for x in [1, 2, 3]:
        rb.push_back(x)
    assert 2 in rb
    assert 99 not in rb
