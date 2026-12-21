import pytest

from barcode import (classify, ean_check_digit, is_valid_ean, is_valid_isbn10,
                     isbn10_check_char, isbn10_to_isbn13)


def test_ean13_check_digit():
    assert ean_check_digit("400638133393") == 1
    assert ean_check_digit("978030640615") == 7
    assert ean_check_digit("590123412345") == 7


def test_ean8_check_digit():
    assert ean_check_digit("7351353") == 7
    assert ean_check_digit("9638507") == 4
    assert ean_check_digit("5512345") == 7


def test_check_digit_zero_when_sum_multiple_of_ten():
    # weighted sum is a multiple of 10 -> check digit must be 0, never 10
    assert ean_check_digit("000000000000") == 0
    assert ean_check_digit("000000000013") == 0
    assert ean_check_digit("0000013") == 0
    assert ean_check_digit("1234567") == 0


def test_check_digit_range_always_single_digit():
    for n in range(0, 2000, 7):
        assert 0 <= ean_check_digit("%07d" % n) <= 9
        assert 0 <= ean_check_digit("%012d" % (n * 91)) <= 9


@pytest.mark.parametrize("bad", ["123456", "12345678", "1234567a", "", "12345678901234"])
def test_check_digit_rejects_bad_body(bad):
    with pytest.raises(ValueError):
        ean_check_digit(bad)


def test_is_valid_ean():
    assert is_valid_ean("4006381333931")
    assert is_valid_ean("73513537")
    assert is_valid_ean("96385074")
    assert is_valid_ean("4006381333904") is False
    assert is_valid_ean("73513538") is False
    assert is_valid_ean("400638133393") is False   # 12 digits is not an EAN here
    assert is_valid_ean("40063813339X1") is False
    assert is_valid_ean("") is False


def test_is_valid_ean_ignores_separators():
    assert is_valid_ean("4006381 333931")
    assert is_valid_ean("978-0-306-40615-7")
    assert is_valid_ean("7351-3537")


def test_isbn10_check_char():
    assert isbn10_check_char("030640615") == "2"
    assert isbn10_check_char("080442957") == "X"
    assert isbn10_check_char("097522980") == "X"
    assert isbn10_check_char("000000000") == "0"
    with pytest.raises(ValueError):
        isbn10_check_char("12345678")
    with pytest.raises(ValueError):
        isbn10_check_char("12345678a")


def test_is_valid_isbn10():
    assert is_valid_isbn10("0306406152")
    assert is_valid_isbn10("0-8044-2957-X")
    assert is_valid_isbn10("0-8044-2957-x")
    assert is_valid_isbn10("0306406153") is False
    assert is_valid_isbn10("X306406152") is False
    assert is_valid_isbn10("030640615") is False
    assert is_valid_isbn10("08044295X7") is False


def test_isbn10_to_isbn13():
    assert isbn10_to_isbn13("0-306-40615-2") == "9780306406157"
    assert isbn10_to_isbn13("080442957X") == "9780804429573"
    with pytest.raises(ValueError):
        isbn10_to_isbn13("0306406153")


def test_classify():
    assert classify("0306406152") == "ISBN-10"
    assert classify("080442957X") == "ISBN-10"
    assert classify("978-0-306-40615-7") == "ISBN-13"
    assert classify("4006381333931") == "EAN-13"
    assert classify("73513537") == "EAN-8"
    assert classify("036000291452") == "UPC-A"
    assert classify("036000291453") is None
    assert classify("hello") is None
    assert classify("") is None
