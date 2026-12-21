import pytest

from ringbuf import RingBuffer


def test_capacity_validation():
    with pytest.raises(ValueError):
        RingBuffer(0)
    with pytest.raises(ValueError):
        RingBuffer(-2)
    assert RingBuffer(1).capacity == 1


def test_append_returns_evicted_and_counts_dropped():
    rb = RingBuffer(3)
    assert [rb.append(i) for i in (1, 2, 3)] == [None, None, None]
    assert len(rb) == 3 and rb.dropped == 0
    assert rb.append(4) == 1
    assert rb.append(5) == 2
    assert len(rb) == 3 and rb.dropped == 2
    assert rb.items() == [3, 4, 5]


def test_items_oldest_first_after_many_wraps():
    rb = RingBuffer(4)
    rb.extend(range(1, 11))
    assert rb.items() == [7, 8, 9, 10]
    assert rb.dropped == 6


def test_last():
    rb = RingBuffer(3)
    assert rb.last(2) == []
    rb.extend([1, 2, 3, 4, 5])
    assert rb.last(2) == [4, 5]
    assert rb.last(3) == [3, 4, 5]
    assert rb.last(10) == [3, 4, 5]
    assert rb.last(1) == [5]


def test_last_zero_or_negative_is_empty():
    rb = RingBuffer(3)
    rb.extend([1, 2, 3])
    assert rb.last(0) == []
    assert rb.last(-1) == []


def test_pop_oldest_then_keep_appending():
    rb = RingBuffer(3)
    rb.extend([1, 2, 3, 4, 5])
    assert rb.pop_oldest() == 3
    assert len(rb) == 2 and rb.items() == [4, 5]
    assert rb.append(6) is None
    assert rb.dropped == 2
    assert rb.append(7) == 4
    assert rb.items() == [5, 6, 7]
    assert rb.dropped == 3


def test_peek_and_pop_on_empty():
    rb = RingBuffer(2)
    with pytest.raises(IndexError):
        rb.peek_oldest()
    with pytest.raises(IndexError):
        rb.pop_oldest()
    rb.append("a")
    assert rb.peek_oldest() == "a" and len(rb) == 1
    assert rb.pop_oldest() == "a"
    with pytest.raises(IndexError):
        rb.pop_oldest()


def test_drain_in_order():
    rb = RingBuffer(3)
    rb.extend("abcde")
    out = []
    while len(rb):
        out.append(rb.pop_oldest())
    assert out == ["c", "d", "e"]
    assert rb.items() == []


def test_resize_shrink_keeps_newest_and_counts_dropped():
    rb = RingBuffer(5)
    rb.extend(range(1, 8))
    assert rb.items() == [3, 4, 5, 6, 7] and rb.dropped == 2
    rb.resize(3)
    assert rb.items() == [5, 6, 7]
    assert rb.capacity == 3
    assert rb.dropped == 4
    rb.append(8)
    assert rb.items() == [6, 7, 8]
    assert rb.dropped == 5


def test_resize_grow_and_same():
    rb = RingBuffer(3)
    rb.extend([1, 2, 3, 4])
    rb.resize(5)
    assert rb.items() == [2, 3, 4] and rb.dropped == 1
    rb.extend([5, 6, 7])
    assert rb.items() == [3, 4, 5, 6, 7]
    rb.resize(5)
    assert rb.items() == [3, 4, 5, 6, 7] and rb.dropped == 2
    with pytest.raises(ValueError):
        rb.resize(0)


def test_clear_keeps_dropped_and_capacity():
    rb = RingBuffer(2)
    rb.extend([1, 2, 3])
    rb.clear()
    assert len(rb) == 0 and rb.items() == [] and rb.dropped == 1 and rb.capacity == 2
    rb.extend([9, 8, 7])
    assert rb.items() == [8, 7]
    assert rb.dropped == 2


def test_none_values_can_be_stored():
    rb = RingBuffer(2)
    rb.extend([None, None, 1])
    assert rb.items() == [None, 1]
    assert len(rb) == 2
