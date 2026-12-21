import pytest

from ratnum import Rat


def test_normalisation():
    assert (Rat(2, 4).num, Rat(2, 4).den) == (1, 2)
    assert (Rat(3, -6).num, Rat(3, -6).den) == (-1, 2)
    assert (Rat(-3, -6).num, Rat(-3, -6).den) == (1, 2)
    assert (Rat(0, -5).num, Rat(0, -5).den) == (0, 1)
    assert (Rat(7).num, Rat(7).den) == (7, 1)
    with pytest.raises(ZeroDivisionError):
        Rat(1, 0)
    for bad in [(1.5, 2), (1, 2.0), ("1", 2), (True, 2)]:
        with pytest.raises(TypeError):
            Rat(*bad)


def test_str_and_mixed():
    assert str(Rat(3, 4)) == "3/4" and str(Rat(-3, 4)) == "-3/4"
    assert str(Rat(10, 5)) == "2" and str(Rat(0, 3)) == "0"
    assert Rat(7, 4).mixed() == "1 3/4"
    assert Rat(-7, 4).mixed() == "-1 3/4"
    assert Rat(3, 4).mixed() == "3/4" and Rat(-3, 4).mixed() == "-3/4"
    assert Rat(8, 4).mixed() == "2" and Rat(-8, 4).mixed() == "-2" and Rat(0, 1).mixed() == "0"


@pytest.mark.parametrize("text,num,den", [
    ("3/4", 3, 4), ("-3/4", -3, 4), ("+6/8", 3, 4), ("  5  ", 5, 1), ("-0", 0, 1), ("10/5", 2, 1),
    ("1 3/4", 7, 4), ("-1 3/4", -7, 4), ("+2   1/2", 5, 2),
    ("0.75", 3, 4), ("-2.5", -5, 2), ("3.", None, None), ("0.0", 0, 1), ("007.50", 15, 2),
    ("0.(3)", 1, 3), ("0.(9)", 1, 1), ("1.2(34)", 611, 495), ("-0.1(6)", -1, 6), ("2.(142857)", 15, 7),
    ("0.(0)", 0, 1),
])
def test_parse_valid(text, num, den):
    if num is None:
        with pytest.raises(ValueError):
            Rat.parse(text)
        return
    r = Rat.parse(text)
    assert (r.num, r.den) == (num, den)


@pytest.mark.parametrize("bad", [
    "", " ", "abc", "1/0", "1/", "/2", "1/-2", "--1", "+-1", "1 4/3", "1 3/3", "1 3/0", "1 -3/4", "1.5/2",
    ".5", "1.(3", "1.()", "1.2.3", "1,5", "1e3", "0x10", "1 / 2", "1/2/3", "- 1", "1_000", "٣",
])
def test_parse_invalid(bad):
    with pytest.raises(ValueError):
        Rat.parse(bad)


def test_parse_non_string():
    for bad in (None, 5, 1.5):
        with pytest.raises(ValueError):
            Rat.parse(bad)


def test_arithmetic_exact():
    a, b = Rat(1, 3), Rat(1, 6)
    assert a + b == Rat(1, 2) and a - b == Rat(1, 6) and a * b == Rat(1, 18) and a / b == Rat(2)
    assert -a == Rat(-1, 3) and abs(Rat(-5, 7)) == Rat(5, 7)
    assert Rat(1, 3) + Rat(1, 3) + Rat(1, 3) == 1
    assert 1 + a == Rat(4, 3) and 2 * a == Rat(2, 3) and 1 - a == Rat(2, 3) and 1 / Rat(3, 5) == Rat(5, 3)
    assert a + 1 == Rat(4, 3) and a / 2 == Rat(1, 6)
    with pytest.raises(ZeroDivisionError):
        a / Rat(0)
    with pytest.raises(ZeroDivisionError):
        a / 0
    with pytest.raises(ZeroDivisionError):
        1 / Rat(0)


def test_power():
    assert Rat(2, 3) ** 3 == Rat(8, 27)
    assert Rat(2, 3) ** -2 == Rat(9, 4)
    assert Rat(-2, 3) ** -3 == Rat(-27, 8)
    assert Rat(5, 7) ** 0 == 1 and Rat(0) ** 0 == 1
    with pytest.raises(ZeroDivisionError):
        Rat(0) ** -1
    with pytest.raises(TypeError):
        Rat(1, 2) ** 0.5


def test_comparison_and_hash():
    assert Rat(1, 3) < Rat(1, 2) <= Rat(2, 4) < Rat(2, 3)
    assert Rat(-1, 2) < Rat(1, 3) and Rat(-1, 2) < Rat(-1, 3)
    assert Rat(3) == 3 and 3 == Rat(6, 2) and Rat(3) != 4 and Rat(1, 2) != 0
    assert Rat(5, 2) > 2 and 3 > Rat(5, 2) and Rat(5, 2) >= 2
    assert hash(Rat(2, 4)) == hash(Rat(1, 2)) and hash(Rat(4, 2)) == hash(2)
    assert len({Rat(1, 2), Rat(2, 4), Rat(-1, -2), Rat(3, 6)}) == 1
    assert sorted([Rat(1, 2), Rat(-1, 3), Rat(3, 4), Rat(0)]) == [Rat(-1, 3), Rat(0), Rat(1, 2), Rat(3, 4)]
    with pytest.raises(TypeError):
        Rat(1, 2) + 0.5
    with pytest.raises(TypeError):
        Rat(1, 2) < "x"


def test_floor_ceil_round_half_away():
    assert Rat(7, 2).floor() == 3 and Rat(7, 2).ceil() == 4
    assert Rat(-7, 2).floor() == -4 and Rat(-7, 2).ceil() == -3
    assert Rat(4).floor() == 4 and Rat(4).ceil() == 4 and Rat(-4).floor() == -4
    assert [Rat(1, 2).round(), Rat(3, 2).round(), Rat(5, 2).round()] == [1, 2, 3]
    assert [Rat(-1, 2).round(), Rat(-3, 2).round(), Rat(-5, 2).round()] == [-1, -2, -3]
    assert Rat(7, 3).round() == 2 and Rat(-7, 3).round() == -2 and Rat(8, 3).round() == 3
    assert Rat(0).round() == 0 and Rat(1, 3).round() == 0 and Rat(-1, 3).round() == 0
    assert isinstance(Rat(7, 2).floor(), int) and isinstance(Rat(7, 2).round(), int)


@pytest.mark.parametrize("n,d,text", [
    (1, 4, "0.25"), (1, 3, "0.(3)"), (1, 6, "0.1(6)"), (1, 7, "0.(142857)"), (-7, 3, "-2.(3)"),
    (5, 1, "5"), (0, 1, "0"), (-1, 2, "-0.5"), (22, 7, "3.(142857)"), (1, 12, "0.08(3)"),
    (1, 8, "0.125"), (1, 11, "0.(09)"), (-1, 6, "-0.1(6)"), (3, 2, "1.5"), (1, 70, "0.0(142857)"),
])
def test_to_decimal(n, d, text):
    assert Rat(n, d).to_decimal() == text


def test_decimal_roundtrip():
    for n, d in [(1, 3), (5, 6), (-22, 7), (13, 8), (1, 97), (355, 113), (-9, 1), (0, 4)]:
        r = Rat(n, d)
        assert Rat.parse(r.to_decimal()) == r


def test_continued_fraction():
    assert Rat(355, 113).continued_fraction() == [3, 7, 16]
    assert Rat(3).continued_fraction() == [3]
    assert Rat(1, 2).continued_fraction() == [0, 2]
    assert Rat(-7, 3).continued_fraction() == [-3, 1, 2]
    assert Rat(415, 93).continued_fraction() == [4, 2, 6, 7]
    assert Rat(0).continued_fraction() == [0]
