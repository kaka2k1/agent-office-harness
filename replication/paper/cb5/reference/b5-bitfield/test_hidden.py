import pytest

from bitreg import mask, extract, insert, decode, encode, set_names, overlaps

FIELDS = [("mode", 0, 2), ("temp", 2, 6, True), ("ready", 8, 1)]


def test_mask():
    assert mask(1) == 1
    assert mask(4) == 15
    assert mask(16) == 0xFFFF
    with pytest.raises(ValueError):
        mask(0)


def test_extract_unsigned():
    assert extract(0xABCD, 4, 8) == 0xBC
    assert extract(0xABCD, 0, 4) == 0xD
    assert extract(0b1010, 1, 1) == 1
    assert extract(0xF0, 4, 4, signed=False) == 15


def test_extract_signed():
    assert extract(0xF0, 4, 4, signed=True) == -1
    assert extract(0x80, 4, 4, signed=True) == -8
    assert extract(0x70, 4, 4, signed=True) == 7
    assert extract(0x80, 0, 8, signed=True) == -128
    assert extract(0xFF, 0, 8, signed=True) == -1


def test_extract_errors():
    with pytest.raises(ValueError):
        extract(5, -1, 2)
    with pytest.raises(ValueError):
        extract(5, 0, 0)


def test_insert_unsigned_keeps_other_bits():
    assert insert(0xFFFF, 4, 4, 0) == 0xFF0F
    assert insert(0x0000, 8, 8, 0xAB) == 0xAB00
    assert insert(0b1010, 0, 2, 0b01) == 0b1001


def test_insert_negative_is_twos_complement_inside_field():
    assert insert(0, 4, 4, -1) == 0xF0
    assert insert(0xFFFF, 4, 4, -8) == 0xFF8F
    assert insert(0, 0, 8, -128) == 0x80
    assert insert(0x100, 0, 8, -2) == 0x1FE


def test_insert_range():
    assert insert(0, 0, 4, 15) == 15
    assert insert(0, 0, 4, -8) == 8
    assert insert(0, 0, 1, 1) == 1
    assert insert(0, 0, 1, -1) == 1
    for bad in (16, -9):
        with pytest.raises(ValueError):
            insert(0, 0, 4, bad)
    with pytest.raises(ValueError):
        insert(0, 0, 1, 2)
    with pytest.raises(ValueError):
        insert(0, -1, 4, 1)


def test_decode():
    assert decode(0b111111001, FIELDS) == {"mode": 1, "temp": -2, "ready": 1}
    assert decode(0, FIELDS) == {"mode": 0, "temp": 0, "ready": 0}
    assert decode(0b000011101, FIELDS) == {"mode": 1, "temp": 7, "ready": 0}
    assert decode(0b111111001, [("temp", 2, 6)]) == {"temp": 62}


def test_encode():
    assert encode({"mode": 2, "temp": -2, "ready": 1}, FIELDS) == 0b111111010
    assert encode({}, FIELDS) == 0
    assert encode({"mode": 3}, FIELDS, base=0b100000100) == 0b100000111
    assert encode({"temp": 0}, FIELDS, base=0x1FF) == 0b100000011


def test_encode_unknown_field():
    with pytest.raises(ValueError):
        encode({"mode": 1, "bogus": 1}, FIELDS)


def test_encode_decode_roundtrip():
    vals = {"mode": 3, "temp": -17, "ready": 1}
    assert decode(encode(vals, FIELDS), FIELDS) == vals


def test_set_names():
    names = {0: "A", 2: "C", 3: "D", 4: "E"}
    assert set_names(0b10101, names) == ["A", "C", "E"]
    assert set_names(0, names) == []
    assert set_names(0b100010, {5: "Z", 1: "A"}) == ["A", "Z"]
    assert set_names(0b11111111, {1: "X"}) == ["X"]


def test_overlaps():
    f = [("a", 0, 4), ("b", 4, 4), ("c", 6, 2)]
    assert overlaps(f) == [("b", "c")]
    assert overlaps([("x", 0, 8), ("y", 2, 2), ("z", 8, 1)]) == [("x", "y")]
    assert overlaps([("a", 0, 4), ("b", 4, 4)]) == []
    assert overlaps([]) == []
