import pytest

from vnwords import amount_in_words, format_vnd, to_words


@pytest.mark.parametrize("n,exp", [
    (0, "không"),
    (1, "một"),
    (5, "năm"),
    (7, "bảy"),
    (9, "chín"),
    (10, "mười"),
    (11, "mười một"),
    (14, "mười bốn"),
    (15, "mười lăm"),
    (19, "mười chín"),
])
def test_below_twenty(n, exp):
    assert to_words(n) == exp


@pytest.mark.parametrize("n,exp", [
    (20, "hai mươi"),
    (21, "hai mươi mốt"),
    (24, "hai mươi tư"),
    (25, "hai mươi lăm"),
    (32, "ba mươi hai"),
    (45, "bốn mươi lăm"),
    (91, "chín mươi mốt"),
    (99, "chín mươi chín"),
])
def test_tens(n, exp):
    assert to_words(n) == exp


@pytest.mark.parametrize("n,exp", [
    (100, "một trăm"),
    (101, "một trăm lẻ một"),
    (105, "một trăm lẻ năm"),
    (110, "một trăm mười"),
    (115, "một trăm mười lăm"),
    (214, "hai trăm mười bốn"),
    (521, "năm trăm hai mươi mốt"),
    (999, "chín trăm chín mươi chín"),
])
def test_hundreds(n, exp):
    assert to_words(n) == exp


@pytest.mark.parametrize("n,exp", [
    (1000, "một nghìn"),
    (1001, "một nghìn không trăm lẻ một"),
    (1010, "một nghìn không trăm mười"),
    (1050, "một nghìn không trăm năm mươi"),
    (1100, "một nghìn một trăm"),
    (2015, "hai nghìn không trăm mười lăm"),
    (21000, "hai mươi mốt nghìn"),
    (15000, "mười lăm nghìn"),
    (100000, "một trăm nghìn"),
    (123456, "một trăm hai mươi ba nghìn bốn trăm năm mươi sáu"),
])
def test_thousands(n, exp):
    assert to_words(n) == exp


@pytest.mark.parametrize("n,exp", [
    (1000000, "một triệu"),
    (1000001, "một triệu không trăm lẻ một"),
    (1001000, "một triệu không trăm lẻ một nghìn"),
    (2000500, "hai triệu năm trăm"),
    (2000015, "hai triệu không trăm mười lăm"),
    (1234567, "một triệu hai trăm ba mươi tư nghìn năm trăm sáu mươi bảy"),
    (10000000, "mười triệu"),
])
def test_millions(n, exp):
    assert to_words(n) == exp


@pytest.mark.parametrize("n,exp", [
    (1000000000, "một tỷ"),
    (1000000005, "một tỷ không trăm lẻ năm"),
    (1050000000, "một tỷ không trăm năm mươi triệu"),
    (999999999999, "chín trăm chín mươi chín tỷ chín trăm chín mươi chín triệu chín trăm chín mươi chín nghìn chín trăm chín mươi chín"),
])
def test_billions(n, exp):
    assert to_words(n) == exp


def test_negative_and_range():
    assert to_words(-1) == "âm một"
    assert to_words(-1050) == "âm một nghìn không trăm năm mươi"
    with pytest.raises(ValueError):
        to_words(10 ** 12)
    with pytest.raises(ValueError):
        to_words(-10 ** 12)


def test_single_spaces_only():
    for n in (1050, 2000015, 1000000005, 21, 100000):
        s = to_words(n)
        assert "  " not in s and s == s.strip()


def test_format_vnd():
    assert format_vnd(0) == "0 đ"
    assert format_vnd(999) == "999 đ"
    assert format_vnd(1000) == "1.000 đ"
    assert format_vnd(1234567) == "1.234.567 đ"
    assert format_vnd(-1500) == "-1.500 đ"
    assert format_vnd(1000000000) == "1.000.000.000 đ"


def test_amount_in_words():
    assert amount_in_words(1500) == "Một nghìn năm trăm đồng"
    assert amount_in_words(-21) == "Âm hai mươi mốt đồng"
    assert amount_in_words(0) == "Không đồng"
    assert amount_in_words(1050) == "Một nghìn không trăm năm mươi đồng"
