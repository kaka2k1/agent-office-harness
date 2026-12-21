import pytest

from ihex import checksum, parse_line, load, to_image


def rec(rtype, addr, data=b""):
    body = bytes([len(data), addr >> 8, addr & 255, rtype]) + bytes(data)
    cs = (-sum(body)) & 0xFF
    return ":" + (body + bytes([cs])).hex().upper()


EOF = ":00000001FF"
KNOWN = ":10010000214601360121470136007EFE09D2190140"


def test_checksum_values():
    assert checksum(b"") == 0
    assert checksum(bytes([0x10])) == 0xF0
    assert checksum(bytes([0x02, 0x00, 0x00, 0x04, 0x00, 0x00])) == 0xFA
    assert checksum(bytes([0x00, 0x00, 0x00, 0x01])) == 0xFF


def test_checksum_zero_when_sum_is_multiple_of_256():
    assert checksum(bytes([0x01, 0xFF])) == 0
    assert checksum(bytes([0xFF, 0x01])) == 0
    assert checksum(bytes([0x80, 0x80])) == 0
    assert checksum(bytes([0xFF] * 4 + [0x04])) == 0


def test_parse_known_record():
    r = parse_line(KNOWN)
    assert r["count"] == 16
    assert r["addr"] == 0x0100
    assert r["type"] == 0
    assert r["data"] == bytes.fromhex("214601360121470136007EFE09D21901")
    assert parse_line(EOF) == {"count": 0, "addr": 0, "type": 1, "data": b""}


def test_parse_accepts_lowercase_and_whitespace():
    r = parse_line("  " + KNOWN.lower() + "\r\n")
    assert r["addr"] == 0x0100 and r["count"] == 16


@pytest.mark.parametrize("bad", [
    KNOWN[1:],
    KNOWN[:-2] + "41",
    KNOWN[:-2],
    KNOWN[:20] + "G" + KNOWN[21:],
    ":",
    "",
    ":10 100000214601360121470136007EFE09D2190140",
    ":0400300002337A1E",
    ":00000001FF00",
])
def test_parse_rejects_bad_lines(bad):
    with pytest.raises(ValueError):
        parse_line(bad)


def test_load_merges_adjacent_records():
    text = "\n".join([rec(0, 0, b"\x01\x02\x03"), rec(0, 3, b"\x04"), rec(0, 0x10, b"\xAA"), EOF])
    assert load(text) == [(0, b"\x01\x02\x03\x04"), (0x10, b"\xaa")]


def test_load_extended_linear_address():
    text = "\n".join([rec(4, 0, b"\x00\x01"), rec(0, 0x0010, b"\xAA\xBB"), rec(4, 0, b"\x00\x02"),
                      rec(0, 0, b"\xCC"), EOF])
    assert load(text) == [(0x10010, b"\xaa\xbb"), (0x20000, b"\xcc")]


def test_load_extended_segment_address():
    text = "\n".join([rec(2, 0, b"\x12\x00"), rec(0, 0x0004, b"\x07"), EOF])
    assert load(text) == [(0x12004, b"\x07")]


def test_load_later_record_overwrites_earlier():
    text = "\n".join([rec(0, 0, b"\x01\x02\x03"), rec(0, 1, b"\xFF"), EOF])
    assert load(text) == [(0, b"\x01\xff\x03")]


def test_load_sorted_regardless_of_record_order():
    text = "\n".join([rec(0, 0x20, b"\x02"), rec(0, 0x00, b"\x01"), EOF])
    assert load(text) == [(0, b"\x01"), (0x20, b"\x02")]


def test_load_eof_rules():
    with pytest.raises(ValueError):
        load(rec(0, 0, b"\x01"))
    with pytest.raises(ValueError):
        load("")
    text = "\r\n".join([rec(0, 0, b"\x01"), "", EOF, "this is garbage", rec(0, 5, b"\x09")])
    assert load(text) == [(0, b"\x01")]
    assert load(EOF) == []


def test_load_start_address_records_ignored_and_unknown_type_rejected():
    text = "\n".join([rec(5, 0, b"\x00\x00\x01\x00"), rec(3, 0, b"\x00\x00\x00\x10"), rec(0, 2, b"\x55"), EOF])
    assert load(text) == [(2, b"\x55")]
    with pytest.raises(ValueError):
        load("\n".join([rec(9, 0, b""), EOF]))
    with pytest.raises(ValueError):
        load("\n".join([rec(4, 0, b"\x00"), EOF]))


def test_to_image():
    segs = [(0x10, b"\x01\x02"), (0x14, b"\x03")]
    assert to_image(segs) == (0x10, b"\x01\x02\xff\xff\x03")
    assert to_image(segs, fill=0) == (0x10, b"\x01\x02\x00\x00\x03")
    assert to_image([]) == (0, b"")
    assert to_image([(5, b"\xaa")]) == (5, b"\xaa")
