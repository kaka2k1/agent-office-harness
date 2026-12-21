import pytest

from baseconv import (convert, from_balanced_ternary, from_base, from_bijective, from_negabinary, to_balanced_ternary,
                      to_base, to_bijective, to_negabinary)


@pytest.mark.parametrize("n,base,text", [
    (0, 2, "0"), (5, 2, "101"), (255, 16, "ff"), (255, 8, "377"), (35, 36, "z"), (36, 36, "10"),
    (-255, 16, "-ff"), (-1, 2, "-1"), (10 ** 20, 36, "l3r41ifs0q5ts"), (7, 10, "7"),
    (1295, 36, "zz"), (-35, 36, "-z"),
])
def test_to_base(n, base, text):
    assert to_base(n, base) == text


def test_to_base_upper_and_sign():
    assert to_base(255, 16, upper=True) == "FF"
    assert to_base(-255, 16, upper=True) == "-FF"
    assert to_base(0, 16, upper=True) == "0"
    assert to_base(10, 11, True) == "A"


def test_from_base_accepts_either_case_and_sign():
    assert from_base("FF", 16) == 255 and from_base("ff", 16) == 255 and from_base("Ff", 16) == 255
    assert from_base("-ff", 16) == -255 and from_base("+ff", 16) == 255
    assert from_base("-0", 10) == 0 and from_base("000", 2) == 0 and from_base("007", 10) == 7
    assert from_base("Zz", 36) == 1295
    assert from_base("10", 36) == 36 and from_base("10", 2) == 2


@pytest.mark.parametrize("s,base", [
    ("", 10), ("-", 10), ("+", 2), ("2", 2), ("8", 8), ("g", 16), ("1 0", 10), (" 10", 10), ("10 ", 10), ("1_000", 10),
    ("--1", 10), ("+-1", 10), ("1.5", 10), ("0x10", 16), ("١", 10), ("\n5", 10), ("z", 35),
])
def test_from_base_invalid(s, base):
    with pytest.raises(ValueError):
        from_base(s, base)


@pytest.mark.parametrize("base", [0, 1, 37, -2, 100])
def test_base_out_of_range(base):
    with pytest.raises(ValueError):
        to_base(5, base)
    with pytest.raises(ValueError):
        from_base("1", base)


def test_type_errors():
    for bad in (1.5, "5", None, True):
        with pytest.raises(TypeError):
            to_base(bad, 10)
        with pytest.raises(TypeError):
            to_negabinary(bad)
        with pytest.raises(TypeError):
            to_balanced_ternary(bad)
        with pytest.raises(TypeError):
            to_bijective(bad)
    with pytest.raises(TypeError):
        to_base(5, 2.0)
    with pytest.raises(ValueError):
        from_base(10, 10)


def test_roundtrip_and_convert():
    for b in (2, 3, 7, 16, 36):
        for n in (-123456789, -36, -1, 0, 1, 35, 36, 99999, 2 ** 70):
            assert from_base(to_base(n, b), b) == n
    assert convert("ff", 16, 2) == "11111111"
    assert convert("-1010", 2, 16, upper=True) == "-A"
    assert convert("zz", 36, 10) == "1295"
    assert convert("0", 2, 36) == "0"
    with pytest.raises(ValueError):
        convert("12", 2, 10)


@pytest.mark.parametrize("n,text", [
    (0, "0"), (1, "1"), (-1, "11"), (2, "110"), (-2, "10"), (3, "111"), (-3, "1101"), (4, "100"), (5, "101"),
    (-6, "1110"), (13, "11101"),
])
def test_negabinary(n, text):
    assert to_negabinary(n) == text
    assert from_negabinary(text) == n


def test_negabinary_roundtrip_and_invalid():
    for n in range(-300, 301):
        s = to_negabinary(n)
        assert "-" not in s and (s == "0" or s[0] == "1")
        assert from_negabinary(s) == n
    assert from_negabinary("0011") == -1       # leading zeros accepted
    for bad in ["", "2", "-1", "1 1", "1.0", None, 101]:
        with pytest.raises(ValueError):
            from_negabinary(bad)


@pytest.mark.parametrize("n,text", [
    (0, "0"), (1, "+"), (-1, "-"), (2, "+-"), (-2, "-+"), (3, "+0"), (4, "++"), (5, "+--"), (-5, "-++"), (8, "+0-"),
    (13, "+++"), (-13, "---"), (14, "+---"),
])
def test_balanced_ternary(n, text):
    assert to_balanced_ternary(n) == text
    assert from_balanced_ternary(text) == n


def test_balanced_ternary_roundtrip_negation_symmetry_invalid():
    for n in range(-400, 401):
        s = to_balanced_ternary(n)
        assert from_balanced_ternary(s) == n
        if n:
            assert s[0] != "0"
            assert to_balanced_ternary(-n) == s.translate(str.maketrans("+-", "-+"))
    assert from_balanced_ternary("00+") == 1
    for bad in ["", "1", "+ -", "2", None]:
        with pytest.raises(ValueError):
            from_balanced_ternary(bad)


@pytest.mark.parametrize("n,text", [
    (1, "A"), (26, "Z"), (27, "AA"), (28, "AB"), (52, "AZ"), (53, "BA"), (78, "BZ"), (702, "ZZ"), (703, "AAA"),
    (16384, "XFD"), (18278, "ZZZ"), (18279, "AAAA"),
])
def test_bijective_spreadsheet_columns(n, text):
    assert to_bijective(n) == text
    assert from_bijective(text) == n


def test_bijective_custom_alphabets_and_unary():
    assert to_bijective(1, "ab") == "a" and to_bijective(2, "ab") == "b" and to_bijective(3, "ab") == "aa"
    assert to_bijective(6, "ab") == "bb" and to_bijective(7, "ab") == "aaa"
    assert from_bijective("bab", "ab") == 2 * 4 + 1 * 2 + 2
    assert to_bijective(5, "|") == "|||||" and from_bijective("|||", "|") == 3
    assert to_bijective(10, "0123456789") == "9" and to_bijective(11, "0123456789") == "00"
    for n in range(1, 400):
        assert from_bijective(to_bijective(n, "xyz"), "xyz") == n


def test_bijective_invalid():
    for bad in [0, -1, -26]:
        with pytest.raises(ValueError):
            to_bijective(bad)
    for bad in ["", "a", "A1", " A", None]:
        with pytest.raises(ValueError):
            from_bijective(bad)
    for alpha in ["", "aa", "abca", None]:
        with pytest.raises(ValueError):
            to_bijective(5, alpha)
        with pytest.raises(ValueError):
            from_bijective("a", alpha)
