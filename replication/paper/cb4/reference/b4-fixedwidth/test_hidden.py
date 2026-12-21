import pytest

from fixedwidth import column_total, parse_file, parse_record, validate_layout

SCHEMA = [
    ("sku", 0, 6, "str"),
    ("qty", 6, 5, "int"),
    ("price", 11, 8, "cents"),
    ("received", 19, 8, "date"),
]


def test_layout_length():
    assert validate_layout(SCHEMA) == 27
    assert validate_layout([]) == 0
    assert validate_layout([("a", 5, 2, "str")]) == 7


def test_layout_adjacent_and_gaps_are_valid():
    assert validate_layout([("a", 0, 3, "str"), ("b", 3, 3, "str")]) == 6
    assert validate_layout([("a", 0, 3, "str"), ("b", 10, 2, "int")]) == 12
    # declaration order does not matter
    assert validate_layout([("b", 3, 3, "str"), ("a", 0, 3, "str"), ("c", 6, 1, "int")]) == 7


@pytest.mark.parametrize("schema", [
    [("a", 0, 3, "str"), ("a", 3, 3, "str")],
    [("a", -1, 3, "str")],
    [("a", 0, 0, "str")],
    [("a", 0, 3, "float")],
    [("a", 0, 4, "str"), ("b", 3, 3, "str")],
    [("b", 2, 4, "str"), ("a", 0, 5, "int")],
    [("a", 0, 6, "str"), ("b", 2, 2, "str")],
])
def test_layout_rejects(schema):
    with pytest.raises(ValueError):
        validate_layout(schema)


def test_parse_record_basic():
    line = "AB-100" + "   12" + "00012345" + "20240131"
    assert parse_record(line, SCHEMA) == {"sku": "AB-100", "qty": 12, "price": 12345, "received": "2024-01-31"}


def test_parse_record_trailing_minus():
    assert parse_record("X1    " + "00042" + "0000012-" + "        ", SCHEMA)["qty"] == 42
    assert parse_record("X1    " + "0004-" + "00012345" + "        ", SCHEMA)["qty"] == -4
    line2 = "X1    " + "  42-" + "0000012-" + "        "
    r2 = parse_record(line2, SCHEMA)
    assert r2["qty"] == -42
    assert r2["price"] == -12
    assert r2["received"] is None


def test_parse_record_leading_signs_and_blank():
    line = "Z     " + "  -17" + "     +99" + "00000000"
    assert parse_record(line, SCHEMA) == {"sku": "Z", "qty": -17, "price": 99, "received": None}
    blank = parse_record("Q", SCHEMA)
    assert blank == {"sku": "Q", "qty": None, "price": None, "received": None}


def test_parse_record_short_and_long_lines():
    line = "AB    " + "    7"          # shorter than the schema
    assert parse_record(line, SCHEMA)["qty"] == 7
    assert parse_record(line, SCHEMA)["price"] is None
    long = "AB    " + "    7" + "00000100" + "20200101" + "EXTRA-JUNK"
    assert parse_record(long, SCHEMA)["received"] == "2020-01-01"


@pytest.mark.parametrize("line", [
    "AB    " + "  1x2" + "00000100" + "20200101",
    "AB    " + "    1" + "000001.0" + "20200101",
    "AB    " + "    1" + "00000100" + "2020-1-1",
    "AB    " + "    -" + "00000100" + "20200101",
])
def test_parse_record_bad_values(line):
    with pytest.raises(ValueError):
        parse_record(line, SCHEMA)


def test_parse_file_crlf_and_blank_lines():
    text = "AA    " + "    1" + "00000100" + "20200101" + "\r\n" + "\r\n" + "   \n" + \
           "BB    " + "    2" + "00000200" + "20200102"
    recs = parse_file(text, SCHEMA)
    assert [r["sku"] for r in recs] == ["AA", "BB"]


def test_parse_file_skip_header_is_physical():
    text = "HEADER LINE\n\nAA    " + "    1" + "00000100" + "20200101\nBB    " + "    2" + "00000200" + "20200102\n"
    recs = parse_file(text, SCHEMA, skip_header=2)
    assert [r["sku"] for r in recs] == ["AA", "BB"]


def test_parse_file_skip_header_one():
    text = "TITLE\nAA    " + "    1" + "00000100" + "20200101\n\nBB    " + "    2" + "00000200" + "20200102"
    assert [r["sku"] for r in parse_file(text, SCHEMA, skip_header=1)] == ["AA", "BB"]
    assert parse_file("", SCHEMA) == []


def test_parse_file_validates_schema():
    with pytest.raises(ValueError):
        parse_file("abc", [("a", 0, 3, "str"), ("b", 2, 3, "str")])


def test_column_total():
    recs = [{"v": 5}, {"v": None}, {"v": -2}]
    assert column_total(recs, "v") == 3
    assert column_total([{"v": None}], "v") == 0
    assert column_total([], "v") == 0
