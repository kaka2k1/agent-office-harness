import pytest

from resistor import decode, format_ohms, encode, nearest_e24


def test_decode_four_band():
    r = decode(["brown", "black", "red", "gold"])
    assert r["ohms"] == pytest.approx(1000.0)
    assert r["tolerance_pct"] == 5.0
    assert r["min"] == pytest.approx(950.0)
    assert r["max"] == pytest.approx(1050.0)
    assert set(r) == {"ohms", "tolerance_pct", "min", "max"}


def test_decode_five_band_uses_three_digits():
    r = decode(["red", "violet", "green", "brown", "brown"])  # 275 * 10 = 2750, 1%
    assert r["ohms"] == pytest.approx(2750.0)
    assert r["tolerance_pct"] == 1.0
    assert r["min"] == pytest.approx(2722.5)
    r2 = decode(["brown", "black", "black", "gold", "red"])  # 100 * 0.1 = 10
    assert r2["ohms"] == pytest.approx(10.0)
    assert r2["tolerance_pct"] == 2.0
    r3 = decode(["yellow", "violet", "black", "silver", "blue"])  # 470 * 0.01 = 4.7
    assert r3["ohms"] == pytest.approx(4.7)
    assert r3["tolerance_pct"] == 0.25


def test_decode_three_band_and_case():
    r = decode(["yellow", "violet", "gold"])
    assert r["ohms"] == pytest.approx(4.7)
    assert r["tolerance_pct"] == 20.0
    assert r["max"] == pytest.approx(4.7 * 1.2)
    r2 = decode(["  Red ", "RED", "Orange", "Silver"])
    assert r2["ohms"] == pytest.approx(22000.0)
    assert r2["tolerance_pct"] == 10.0


@pytest.mark.parametrize("bands", [
    ["red"],
    ["red", "red", "red", "red", "red", "red"],
    ["gold", "red", "red", "gold"],
    ["red", "silver", "red", "gold"],
    ["red", "red", "pink", "gold"],
    ["red", "red", "red", "black"],
    ["red", "red", "red", "white"],
    ["red", "red", "gold", "orange"],
    ["red", "red", "gold", "gold", "yellow"],
])
def test_decode_errors(bands):
    with pytest.raises(ValueError):
        decode(bands)


@pytest.mark.parametrize("ohms,expected", [
    (4700, "4.7k"),
    (1000, "1k"),
    (10, "10"),
    (0.47, "0.47"),
    (2200000, "2.2M"),
    (1e9, "1G"),
    (1e6, "1M"),
    (999, "999"),
    (330, "330"),
    (4.7, "4.7"),
    (47000, "47k"),
    (1500000000, "1.5G"),
])
def test_format_ohms(ohms, expected):
    assert format_ohms(ohms) == expected


def test_encode_examples():
    assert encode(4.7) == ["yellow", "violet", "gold", "gold"]
    assert encode(1) == ["brown", "black", "gold", "gold"]
    assert encode(0.47) == ["yellow", "violet", "silver", "gold"]
    assert encode(10) == ["brown", "black", "black", "gold"]
    assert encode(4700, 1) == ["yellow", "violet", "red", "brown"]
    assert encode(1e6, 10) == ["brown", "black", "green", "silver"]


def test_encode_five_band():
    assert encode(4.75, 5, 5) == ["yellow", "violet", "green", "silver", "gold"]
    assert encode(100, 1, 5) == ["brown", "black", "black", "black", "brown"]
    assert encode(2750, 0.1, 5) == ["red", "violet", "green", "brown", "violet"]


@pytest.mark.parametrize("ohms", [4.75, 123, 1234, 0.123, 0.001, 1e11, 0, -5])
def test_encode_not_representable(ohms):
    with pytest.raises(ValueError):
        encode(ohms)


def test_encode_bad_args():
    with pytest.raises(ValueError):
        encode(100, 20)
    with pytest.raises(ValueError):
        encode(100, 3)
    with pytest.raises(ValueError):
        encode(100, 5, 3)
    with pytest.raises(ValueError):
        encode(100, 5, 6)


def test_encode_decode_roundtrip():
    for ohms in (0.1, 0.22, 3.3, 68, 470, 2200, 33000, 560000, 8.2e6, 1.5e9):
        out = decode(encode(ohms, 2))
        assert out["ohms"] == pytest.approx(ohms)
        assert out["tolerance_pct"] == 2.0


@pytest.mark.parametrize("ohms,expected", [
    (1.5495, 1.6),
    (1.5489, 1.5),
    (4.7, 4.7),
    (4800, 4700.0),
    (9.5, 9.1),
    (9.6, 10.0),
    (9.4, 9.1),
    (0.95, 0.91),
    (0.96, 1.0),
    (95, 91.0),
    (1e6, 1000000.0),
    (0.047, 0.047),
])
def test_nearest_e24(ohms, expected):
    assert nearest_e24(ohms) == pytest.approx(expected)


def test_nearest_e24_tie_and_errors():
    # 1.0 and 1.2 are not neighbours; geometric tie needs exact ratio equality -> choose smaller
    assert nearest_e24(1.0) == 1.0
    with pytest.raises(ValueError):
        nearest_e24(0)
    with pytest.raises(ValueError):
        nearest_e24(-3)
