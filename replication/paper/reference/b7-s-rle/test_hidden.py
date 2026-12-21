import pytest

from rle import compress_ratio, decode, encode, runs


def test_runs():
    assert runs("aaabccdd") == [("a", 3), ("b", 1), ("c", 2), ("d", 2)]
    assert runs("") == []
    assert runs("xyz") == [("x", 1), ("y", 1), ("z", 1)]


def test_encode_basic_always_writes_count():
    assert encode("aaabcc") == "3a1b2c"
    assert encode("a") == "1a"
    assert encode("") == ""
    assert encode("abc") == "1a1b1c"


def test_encode_long_run_multi_digit_count():
    assert encode("z" * 12) == "12z"
    assert encode("x" * 100 + "y") == "100x1y"


def test_encode_escapes_digits():
    assert encode("11") == "2\\1"
    assert encode("a1") == "1a1\\1"
    assert encode("007") == "2\\01\\7"
    assert encode("5" * 10) == "10\\5"


def test_encode_escapes_backslash():
    assert encode("\\") == "1\\\\"
    assert encode("a\\\\b") == "1a2\\\\1b"


def test_decode_basic():
    assert decode("3a1b2c") == "aaabcc"
    assert decode("") == ""
    assert decode("12z") == "z" * 12
    assert decode("2\\1") == "11"
    assert decode("1\\\\") == "\\"


def test_decode_other_characters_are_literal():
    assert decode("2 1\n3-") == "  \n---"
    assert decode("1é2😀") == "é😀😀"


@pytest.mark.parametrize("s", ["", "a", "aaaa", "ab12", "1\\1", "\\\\\\", "99999", "x\ny", "héééé", "0", "a" * 30 + "7" * 11])
def test_roundtrip(s):
    assert decode(encode(s)) == s


@pytest.mark.parametrize("bad", ["a", "3", "a3", "3a2", "0a", "00a", "03a", "2\\", "2\\x", "1\\a", "\\1", "ab"])
def test_decode_malformed_raises(bad):
    with pytest.raises(ValueError):
        decode(bad)


def test_multi_digit_count_then_escaped_digit():
    assert decode("12\\3") == "3" * 12
    assert encode("3" * 12) == "12\\3"


def test_compress_ratio():
    assert compress_ratio("") == 1.0
    assert compress_ratio("aaaa") == pytest.approx(2 / 4)
    assert compress_ratio("abcd") == pytest.approx(8 / 4)
    assert compress_ratio("11") == pytest.approx(3 / 2)
