import pytest

from hexdump import hexdump, parse_hexdump


def test_documented_example():
    assert hexdump(b"Hello, world!\n") == (
        "00000000  48 65 6c 6c 6f 2c 20 77  6f 72 6c 64 21 0a        |Hello, world!.|"
    )


def test_full_lines_and_gap():
    data = bytes(range(0x41, 0x41 + 16))
    assert hexdump(data) == "00000000  41 42 43 44 45 46 47 48  49 4a 4b 4c 4d 4e 4f 50  |ABCDEFGHIJKLMNOP|"


def test_two_lines_last_partial_alignment():
    data = bytes(range(0x30, 0x30 + 20))
    lines = hexdump(data).split("\n")
    assert lines == [
        "00000000  30 31 32 33 34 35 36 37  38 39 3a 3b 3c 3d 3e 3f  |0123456789:;<=>?|",
        "00000010  40 41 42 43                                       |@ABC|",
    ]
    assert lines[0].index("|") == lines[1].index("|") == 60


def test_partial_line_crossing_the_gap():
    # 10 bytes: the gap after byte 8 must be present, padding fills the rest
    out = hexdump(bytes(range(10)))
    assert out == "00000000  00 01 02 03 04 05 06 07  08 09                    |..........|"
    # 3 bytes: no gap in the data, padding still keeps the '|' column aligned
    out3 = hexdump(b"abc")
    assert out3 == "00000000  61 62 63                                          |abc|"
    assert out3.index("|") == out.index("|") == 60


def test_ascii_column_boundaries():
    data = bytes([0x1F, 0x20, 0x41, 0x7C, 0x7E, 0x7F, 0x80, 0xFF, 0x00])
    out = hexdump(data)
    assert out.endswith("|. A|~....|")
    assert out.startswith("00000000  1f 20 41 7c 7e 7f 80 ff  00 ")


def test_width_and_start():
    out = hexdump(b"ABCDEFGHIJ", width=4, start=0x1000)
    assert out.split("\n") == [
        "00001000  41 42 43 44  |ABCD|",
        "00001004  45 46 47 48  |EFGH|",
        "00001008  49 4a        |IJ|",
    ]
    out8 = hexdump(b"ABCDEFGHI", width=8)
    assert out8.split("\n") == [
        "00000000  41 42 43 44 45 46 47 48  |ABCDEFGH|",
        "00000008  49                       |I|",
    ]
    assert hexdump(b"x", width=1) == "00000000  78  |x|"
    assert hexdump(b"xy", width=1, start=0xFFFFFFFF) == "ffffffff  78  |x|\n100000000  79  |y|"


def test_empty_and_bytearray_and_errors():
    assert hexdump(b"") == ""
    assert hexdump(bytearray(b"a")).startswith("00000000  61 ")
    for bad in (0, -1, 2.5, "8", None):
        with pytest.raises(ValueError):
            hexdump(b"abc", width=bad)
    for bad in (-1, 1.5, None):
        with pytest.raises(ValueError):
            hexdump(b"abc", start=bad)


def test_parse_roundtrip_default_width():
    data = bytes(range(256)) * 2 + b"tail"
    assert parse_hexdump(hexdump(data)) == data
    assert parse_hexdump("") == b""
    assert parse_hexdump("\n  \n") == b""


def test_parse_roundtrip_other_widths_and_start():
    data = bytes((i * 7) % 256 for i in range(53))
    for width in (1, 3, 8, 9, 16, 20):
        assert parse_hexdump(hexdump(data, width=width, start=0x20)) == data


def test_parse_pipe_characters_in_ascii_column():
    data = b"a|b|c||d|" + b"|" * 8 + b"|xy"
    text = hexdump(data)
    assert text.count("|") > 4
    assert parse_hexdump(text) == data
    assert parse_hexdump("00000000  7c 7c  ||||") == b"||"


def test_parse_accepts_uppercase_and_no_ascii_column():
    assert parse_hexdump("0000  DE AD be ef") == b"\xde\xad\xbe\xef"
    assert parse_hexdump("10  01 02\n12  03") == b"\x01\x02\x03"
    assert parse_hexdump("00000000  41 42  |AB|\r\n00000002  43  |C|\r\n") == b"ABC"


@pytest.mark.parametrize("bad", [
    "00000000  41 42  |AB|\n00000003  43  |C|",
    "00000000  41 42  |AB|\n00000001  43  |C|",
    "00000000  41 4  |A|",
    "00000000  41 424  |A|",
    "00000000  4g  |?|",
    "zz  41  |A|",
    "  |A|",
    "|A|",
])
def test_parse_errors(bad):
    with pytest.raises(ValueError):
        parse_hexdump(bad)
