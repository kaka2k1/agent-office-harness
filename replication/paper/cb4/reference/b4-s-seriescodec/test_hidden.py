import pytest

from seriescodec import (compress_series, compression_ratio, decompress_series, delta_decode, delta_encode,
                         rle_decode, rle_encode)


def test_rle_encode_basic():
    assert rle_encode([1, 1, 2, 2, 2, 3]) == [(1, 2), (2, 3), (3, 1)]
    assert rle_encode(["a"]) == [("a", 1)]


def test_rle_encode_empty():
    assert rle_encode([]) == []
    assert rle_decode([]) == []


def test_rle_non_adjacent_equal_values_are_separate_runs():
    assert rle_encode([5, 7, 5, 5, 7]) == [(5, 1), (7, 1), (5, 2), (7, 1)]


def test_rle_roundtrip_strings_and_none():
    data = ["ok", "ok", None, None, None, "err", "ok"]
    assert rle_decode(rle_encode(data)) == data


def test_rle_returns_tuples():
    runs = rle_encode([0, 0])
    assert runs == [(0, 2)]
    assert isinstance(runs[0], tuple)


@pytest.mark.parametrize("bad", [0, -1, 1.5, "2", True, None])
def test_rle_decode_rejects_bad_counts(bad):
    with pytest.raises(ValueError):
        rle_decode([("x", 1), ("y", bad)])


def test_delta_encode_basic():
    assert delta_encode([10, 12, 11, 11, 20]) == [10, 2, -1, 0, 9]
    assert delta_encode([7]) == [7]
    assert delta_encode([]) == []


def test_delta_decode_basic():
    assert delta_decode([10, 2, -1, 0, 9]) == [10, 12, 11, 11, 20]
    assert delta_decode([]) == []


def test_delta_roundtrip_negative_start():
    data = [-5, -3, -3, 4, 0]
    assert delta_decode(delta_encode(data)) == data


def test_compress_constant_series():
    assert compress_series([5, 5, 5, 5]) == [(5, 1), (0, 3)]


def test_compress_linear_ramp():
    assert compress_series([100, 101, 102, 103, 104]) == [(100, 1), (1, 4)]
    assert decompress_series([(100, 1), (1, 4)]) == [100, 101, 102, 103, 104]


def test_compress_roundtrip_and_empty():
    data = [3, 3, 3, 9, 9, 1, 1, 1, 1, 2]
    assert decompress_series(compress_series(data)) == data
    assert compress_series([]) == []
    assert decompress_series([]) == []


def test_compression_ratio():
    assert compression_ratio([]) == 1.0
    # [5,5,5,5] -> 2 runs -> 4 stored numbers / 4 values
    assert compression_ratio([5, 5, 5, 5]) == pytest.approx(1.0)
    assert compression_ratio([0, 1, 2, 3, 4, 5, 6, 7]) == pytest.approx(4 / 8)
    assert compression_ratio([1]) == pytest.approx(2.0)
