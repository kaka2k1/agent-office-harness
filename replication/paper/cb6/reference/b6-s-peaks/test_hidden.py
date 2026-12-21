import pytest

from peaks import find_peaks, find_valleys, peak_report


def test_simple_peaks():
    assert find_peaks([0, 2, 1, 3, 0]) == [1, 3]
    assert find_peaks([1, 3, 2]) == [1]
    assert find_peaks([5, 4, 3, 2]) == []
    assert find_peaks([1, 2, 3, 4]) == []


def test_ends_are_never_peaks():
    assert find_peaks([9, 1, 9]) == []
    assert find_peaks([1, 5, 1, 9]) == [1]
    assert find_peaks([9, 1, 5, 1, 9]) == [2]


def test_too_short_series():
    assert find_peaks([]) == []
    assert find_peaks([1]) == []
    assert find_peaks([1, 2]) == []
    assert find_valleys([3, 1]) == []


def test_plateau_is_one_peak_at_lower_middle():
    assert find_peaks([0, 3, 3, 0]) == [1]
    assert find_peaks([0, 3, 3, 3, 0]) == [2]
    assert find_peaks([0, 3, 3, 3, 3, 0]) == [2]
    assert find_peaks([0, 1, 1, 0, 2, 2, 2, 2, 2, 1]) == [1, 6]


def test_plateau_must_have_lower_neighbours_on_both_sides():
    assert find_peaks([0, 3, 3, 4, 0]) == [3]       # rising plateau is not a peak
    assert find_peaks([5, 3, 3, 0]) == []           # falling plateau
    assert find_peaks([0, 2, 2]) == []              # plateau reaching the end
    assert find_peaks([2, 2, 1, 4, 4, 0]) == [3]


def test_min_height_inclusive():
    v = [0, 5, 0, 3, 0, 4, 0]
    assert find_peaks(v, min_height=4) == [1, 5]
    assert find_peaks(v, min_height=5) == [1]
    assert find_peaks(v, min_height=5.5) == []
    assert find_peaks(v, min_height=None) == [1, 3, 5]
    assert find_peaks(v, min_height=-100) == [1, 3, 5]


def test_min_distance_keeps_tallest():
    v = [0, 5, 0, 7, 0, 4, 0, 6, 0]
    assert find_peaks(v) == [1, 3, 5, 7]
    assert find_peaks(v, min_distance=2) == [1, 3, 5, 7]
    assert find_peaks(v, min_distance=3) == [3, 7]
    assert find_peaks(v, min_distance=5) == [3]


def test_min_distance_suppression_uses_only_kept_peaks_and_ties_prefer_left():
    v = [0, 5, 0, 5, 0, 5, 0]
    # all equal height: leftmost kept first, then those >= min_distance away
    assert find_peaks(v, min_distance=4) == [1, 5]
    assert find_peaks(v, min_distance=3) == [1, 5]
    assert find_peaks(v, min_distance=2) == [1, 3, 5]
    # chain: 3 is suppressed by 4(tallest) and must NOT suppress 1 or 5-ish later peaks
    w = [0, 6, 0, 8, 0, 9, 0]
    assert find_peaks(w, min_distance=3) == [1, 5]
    assert find_peaks(w, min_distance=4) == [1, 5]
    assert find_peaks(w, min_distance=5) == [5]


def test_valleys_mirror_rules():
    v = [5, 1, 4, 0, 0, 3, 2, 6]
    assert find_valleys(v) == [1, 3, 6]
    assert find_valleys(v, max_height=1) == [1, 3]
    assert find_valleys(v, max_height=0) == [3]
    assert find_valleys(v, min_distance=3) == [3, 6]


def test_peak_report_and_validation():
    assert peak_report([0, 2, 0, 5, 0], min_height=3) == [{"index": 3, "value": 5}]
    assert peak_report([1, 2]) == []
    with pytest.raises(ValueError):
        find_peaks([0, 1, 0], min_distance=0)
    with pytest.raises(ValueError):
        find_valleys([1, 0, 1], min_distance=-2)
    with pytest.raises(ValueError):
        peak_report([0, 1, 0], min_distance=0)
