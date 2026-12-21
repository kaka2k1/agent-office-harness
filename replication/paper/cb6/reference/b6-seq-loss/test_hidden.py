import pytest

from seqloss import analyze, missing, unwrap


def test_unwrap_simple_and_empty():
    assert unwrap([]) == []
    assert unwrap([5]) == [5]
    assert unwrap([1, 2, 3]) == [1, 2, 3]


def test_unwrap_forward_wraparound():
    assert unwrap([250, 251, 253, 255, 0, 1, 3], bits=8) == [250, 251, 253, 255, 256, 257, 259]
    assert unwrap([65534, 65535, 0, 1]) == [65534, 65535, 65536, 65537]


def test_unwrap_two_wraps():
    seqs = [0, 100, 200, 44, 144, 244, 88]
    assert unwrap(seqs, bits=8) == [0, 100, 200, 300, 400, 500, 600]


def test_unwrap_backward_across_zero_can_be_negative():
    assert unwrap([2, 255], bits=8) == [2, -1]
    assert unwrap([1, 0, 255, 254], bits=8) == [1, 0, -1, -2]


def test_unwrap_exactly_half_range_is_forward():
    assert unwrap([0, 128], bits=8) == [0, 128]
    assert unwrap([10, 138], bits=8) == [10, 138]
    assert unwrap([0, 129], bits=8) == [0, -127]
    assert unwrap([0, 127], bits=8) == [0, 127]


def test_unwrap_uses_raw_previous_for_reordering():
    assert unwrap([10, 12, 11, 13]) == [10, 12, 11, 13]


@pytest.mark.parametrize("seqs,bits", [([256], 8), ([-1], 8), ([0, 70000], 16), ([1], 1), ([1], 0)])
def test_unwrap_invalid(seqs, bits):
    with pytest.raises(ValueError):
        unwrap(seqs, bits)


def test_analyze_clean_stream():
    assert analyze([1, 2, 3, 4]) == {"received": 4, "unique": 4, "duplicates": 0, "reordered": 0,
                                     "lost": 0, "loss_rate": 0.0}


def test_analyze_loss_across_wrap():
    r = analyze([250, 251, 253, 255, 0, 1, 3], bits=8)
    assert r == {"received": 7, "unique": 7, "duplicates": 0, "reordered": 0, "lost": 3, "loss_rate": 0.3}


def test_analyze_duplicates_do_not_hide_loss():
    r = analyze([1, 1, 1, 4])
    assert r["received"] == 4 and r["unique"] == 2 and r["duplicates"] == 2
    assert r["lost"] == 2 and r["loss_rate"] == 0.5


def test_analyze_reordered_and_late_duplicate():
    r = analyze([10, 12, 11, 13])
    assert r["reordered"] == 1 and r["lost"] == 0 and r["duplicates"] == 0
    r = analyze([10, 12, 11, 11])
    assert r["reordered"] == 1 and r["duplicates"] == 1 and r["unique"] == 3
    r = analyze([5, 7, 6, 4])
    assert r["reordered"] == 2 and r["lost"] == 0


def test_analyze_backward_before_first():
    r = analyze([2, 255], bits=8)
    assert r["unique"] == 2 and r["reordered"] == 1
    assert r["lost"] == 2 and r["loss_rate"] == 0.5


def test_analyze_empty_and_single():
    assert analyze([]) == {"received": 0, "unique": 0, "duplicates": 0, "reordered": 0, "lost": 0, "loss_rate": 0.0}
    assert analyze([9]) == {"received": 1, "unique": 1, "duplicates": 0, "reordered": 0, "lost": 0, "loss_rate": 0.0}


def test_missing_raw_numbers_in_extended_order():
    assert missing([250, 251, 253, 255, 0, 1, 3], bits=8) == [252, 254, 2]
    assert missing([65534, 1]) == [65535, 0]
    assert missing([1, 2, 3]) == []
    assert missing([]) == []
    assert missing([5, 5, 8]) == [6, 7]
    assert missing([2, 255], bits=8) == [0, 1]
