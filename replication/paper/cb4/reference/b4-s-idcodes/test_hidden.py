import pytest

from idcodes import check_char, is_valid, make_code, next_code, parse_code


def test_check_char_known_values():
    assert check_char("A1") == "O"
    assert check_char("ZZ") == "2"
    assert check_char("0") == "0"
    assert check_char("ABC000001") == "F"


def test_check_char_validation():
    for bad in ["", "a1", "A-1", "A 1", "ÀB"]:
        with pytest.raises(ValueError):
            check_char(bad)


def test_make_code_format():
    assert make_code("ABC", 1) == "ABC-000001-F"
    assert make_code("XYZ", 123456) == "XYZ-123456-B"
    assert make_code("QRS", 0) == "QRS-000000-7"
    assert make_code("AAA", 999999) == "AAA-999999-D"
    assert make_code("HRD", 42) == "HRD-000042-D"


@pytest.mark.parametrize("prefix,serial", [
    ("AB", 1), ("ABCD", 1), ("abc", 1), ("A1C", 1), ("ABC", -1), ("ABC", 1000000), ("ABC", 1.0), ("ABC", "1"), ("ABC", True),
])
def test_make_code_rejects(prefix, serial):
    with pytest.raises(ValueError):
        make_code(prefix, serial)


def test_is_valid_accepts_generated_codes():
    for prefix, serial in [("ABC", 1), ("XYZ", 123456), ("QRS", 0), ("AAA", 999999), ("HRD", 42), ("MNO", 31337)]:
        assert is_valid(make_code(prefix, serial)) is True


def test_is_valid_wrong_check_char():
    assert is_valid("ABC-000001-F") is True
    assert is_valid("ABC-000001-G") is False
    assert is_valid("ABC-000001-0") is False


def test_is_valid_detects_single_character_and_transposition_errors():
    assert is_valid("ABC-000002-F") is False
    assert is_valid("ABD-000001-F") is False
    # adjacent transposition of two different digits is caught by Luhn
    good = make_code("HRD", 120345)
    swapped = good.replace("120345", "102345")
    assert is_valid(good) and not is_valid(swapped)


def test_is_valid_normalizes_case_and_whitespace():
    assert is_valid("  abc-000001-f ") is True
    assert is_valid("Abc-000001-F\n") is True


@pytest.mark.parametrize("bad", ["", "ABC000001F", "ABC-00001-F", "ABC-0000001-F", "AB-000001-F", "ABC-000001", "ABC-000001-FF",
                                 "ABC_000001_F", "ABC-00000a-F", "123-000001-F", None, 123, b"ABC-000001-F", ["ABC-000001-F"]])
def test_is_valid_never_raises_on_malformed(bad):
    assert is_valid(bad) is False


def test_parse_code():
    assert parse_code("ABC-000001-F") == {"prefix": "ABC", "serial": 1, "check": "F"}
    assert parse_code(" xyz-123456-b ") == {"prefix": "XYZ", "serial": 123456, "check": "B"}


def test_parse_code_raises_when_invalid():
    for bad in ["ABC-000001-G", "nonsense", None]:
        with pytest.raises(ValueError):
            parse_code(bad)


def test_next_code():
    assert next_code("ABC-000001-F") == make_code("ABC", 2)
    assert next_code("abc-000009-" + make_code("ABC", 9)[-1].lower()) == make_code("ABC", 10)
    assert next_code(make_code("QRS", 999998)) == make_code("QRS", 999999)


def test_next_code_overflow_and_invalid():
    with pytest.raises(ValueError):
        next_code("AAA-999999-D")
    with pytest.raises(ValueError):
        next_code("AAA-000001-Z")
