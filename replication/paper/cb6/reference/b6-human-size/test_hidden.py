import pytest

from human_size import format_size, parse_size


@pytest.mark.parametrize("n,exp", [
    (0, "0 B"),
    (1, "1 B"),
    (1023, "1023 B"),
    (1024, "1.0 KiB"),
    (1536, "1.5 KiB"),
    (10 * 1024 * 1024, "10.0 MiB"),
    (1024 ** 3, "1.0 GiB"),
    (-5, "-5 B"),
    (-1536, "-1.5 KiB"),
])
def test_format_binary_basic(n, exp):
    assert format_size(n) == exp


def test_format_si():
    assert format_size(999, binary=False) == "999 B"
    assert format_size(1000, binary=False) == "1.0 kB"
    assert format_size(1500, binary=False) == "1.5 kB"
    assert format_size(2_500_000, binary=False) == "2.5 MB"
    assert format_size(1024, binary=False) == "1.0 kB"


def test_half_up_rounding_exact():
    assert format_size(1280) == "1.3 KiB"          # 1.25 -> 1.3 (float formatting gives 1.2)
    assert format_size(1280 * 1024) == "1.3 MiB"
    assert format_size(1792) == "1.8 KiB"          # 1.75
    assert format_size(2560, digits=0) == "3 KiB"  # 2.5 -> 3
    assert format_size(1536, digits=0) == "2 KiB"
    assert format_size(1500, binary=False, digits=0) == "2 kB"
    assert format_size(2500, binary=False, digits=0) == "3 kB"


def test_digits_variants():
    assert format_size(1536, digits=2) == "1.50 KiB"
    assert format_size(1024, digits=3) == "1.000 KiB"
    assert format_size(1024, digits=0) == "1 KiB"
    with pytest.raises(ValueError):
        format_size(10, digits=-1)


def test_rollover_to_next_unit():
    assert format_size(1048575) == "1.0 MiB"
    assert format_size(1048575, digits=2) == "1.00 MiB"
    assert format_size(999999, binary=False) == "1.0 MB"
    assert format_size(1024 ** 2 - 1, digits=0) == "1 MiB"
    assert format_size(-1048575) == "-1.0 MiB"


def test_no_rollover_when_not_needed():
    assert format_size(1047552) == "1023.0 KiB"
    assert format_size(1048000) == "1023.4 KiB"


def test_top_unit_is_pib():
    assert format_size(1024 ** 5) == "1.0 PiB"
    assert format_size(1024 ** 6) == "1024.0 PiB"
    assert format_size(10 ** 18, binary=False) == "1000.0 PB"


@pytest.mark.parametrize("text,exp", [
    ("512", 512),
    ("512 B", 512),
    ("1KiB", 1024),
    ("1.5 KiB", 1536),
    ("10MB", 10_000_000),
    ("10 mb", 10_000_000),
    ("2 g", 2 * 1024 ** 3),
    ("3K", 3072),
    ("  7 kb  ", 7000),
    ("1 TiB", 1024 ** 4),
    ("0.5 KiB", 512),
])
def test_parse_ok(text, exp):
    v = parse_size(text)
    assert v == exp and isinstance(v, int)


def test_parse_kb_is_decimal_kib_is_binary():
    assert parse_size("10 KB") == 10000
    assert parse_size("10 kB") == 10000
    assert parse_size("10 KiB") == 10240
    assert parse_size("10 k") == 10240


def test_parse_rounds_half_up():
    assert parse_size("1.0005 kB") == 1001
    assert parse_size("1.0004 kB") == 1000
    assert parse_size("0.0005 KB") == 1


@pytest.mark.parametrize("text", ["", "   ", "abc", "-5 KB", "5 XB", "1.5.2 KB", "KB", "5 K B", "1,5 KB"])
def test_parse_invalid(text):
    with pytest.raises(ValueError):
        parse_size(text)
