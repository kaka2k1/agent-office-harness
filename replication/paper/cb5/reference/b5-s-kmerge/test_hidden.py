import pytest

from kmerge import gaps, merge_streams, merge_window

A = [(1, "a1"), (4, "a4"), (9, "a9")]
B = [(2, "b2"), (4, "b4"), (4, "b4b"), (10, "b10")]
C = [(4, "a4"), (5, "c5")]


def test_basic_merge_and_stream_index():
    out = merge_streams([A, B])
    assert out == [(1, "a1", 0), (2, "b2", 1), (4, "a4", 0), (4, "b4", 1), (4, "b4b", 1), (9, "a9", 0), (10, "b10", 1)]


def test_ties_ordered_by_stream_then_position():
    out = merge_streams([[(5, "x1"), (5, "x2")], [(5, "y1")], [(5, "z1"), (5, "z2")]])
    assert [p for _, p, _ in out] == ["x1", "x2", "y1", "z1", "z2"]
    out = merge_streams([[(5, "later")], [(1, "early"), (5, "tie")]])
    assert [p for _, p, _ in out] == ["early", "later", "tie"]


def test_empty_inputs():
    assert merge_streams([]) == []
    assert merge_streams([[], []]) == []
    assert merge_streams([[], A]) == [(1, "a1", 1), (4, "a4", 1), (9, "a9", 1)]


def test_unsorted_stream_raises_even_if_other_streams_fine():
    with pytest.raises(ValueError):
        merge_streams([A, [(3, "x"), (2, "y")]])
    with pytest.raises(ValueError):
        merge_streams([[(3, "x"), (2, "y")]], dedupe=True)
    merge_streams([[(3, "x"), (3, "y")]])       # equal timestamps are fine (non-decreasing)


def test_dedupe_same_ts_and_payload_keeps_lowest_stream():
    out = merge_streams([A, C], dedupe=True)
    assert out == [(1, "a1", 0), (4, "a4", 0), (5, "c5", 1), (9, "a9", 0)]
    out = merge_streams([A, C])
    assert (4, "a4", 1) in out and len(out) == 5


def test_dedupe_does_not_merge_different_payloads_or_timestamps():
    out = merge_streams([[(1, "x"), (2, "x")], [(1, "y")]], dedupe=True)
    assert out == [(1, "x", 0), (1, "y", 1), (2, "x", 0)]


def test_dedupe_inside_one_stream_and_unhashable_payloads():
    out = merge_streams([[(1, {"v": 1}), (1, {"v": 1}), (1, {"v": 2})], [(1, {"v": 2})]], dedupe=True)
    assert out == [(1, {"v": 1}, 0), (1, {"v": 2}, 0)]


def test_dedupe_scans_whole_timestamp_group():
    # duplicate is not adjacent: x, y, x all at ts 7
    out = merge_streams([[(7, "x"), (7, "y")], [(7, "x")]], dedupe=True)
    assert out == [(7, "x", 0), (7, "y", 0)]


def test_float_timestamps_and_input_untouched():
    s1 = [(0.5, "a"), (1.5, "b")]
    s2 = [(1.0, "c")]
    out = merge_streams([s1, s2])
    assert [p for _, p, _ in out] == ["a", "c", "b"]
    assert s1 == [(0.5, "a"), (1.5, "b")]


def test_merge_window_half_open():
    assert merge_window([A, B], 2, 9) == [(2, "b2", 1), (4, "a4", 0), (4, "b4", 1), (4, "b4b", 1)]
    assert merge_window([A, B], 9, 10) == [(9, "a9", 0)]
    assert merge_window([A, B], 20, 30) == []
    assert merge_window([A, C], 4, 5, dedupe=True) == [(4, "a4", 0)]


def test_gaps_strictly_greater():
    merged = merge_streams([A, B])
    assert gaps(merged, 5) == []                     # 9 - 4 == 5 is not > 5
    assert gaps(merged, 4) == [(4, 9)]
    assert gaps(merged, 1) == [(2, 4), (4, 9)]
    assert gaps(merged, 0) == [(1, 2), (2, 4), (4, 9), (9, 10)]
    assert gaps([], 1) == [] and gaps([(1, "x", 0)], 0) == []
