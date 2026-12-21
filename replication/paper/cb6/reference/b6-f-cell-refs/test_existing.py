import pytest

from cellrefs import (col_to_index, expand_range, fill_down, format_ref, index_to_col, parse_ref,
                      shift_formula, shift_ref)


def test_columns():
    assert [col_to_index(c) for c in ("A", "Z", "AA", "AZ", "BA", "ZZ", "AAA")] == [1, 26, 27, 52, 53, 702, 703]
    assert [index_to_col(i) for i in (1, 26, 27, 52, 53, 702, 703)] == ["A", "Z", "AA", "AZ", "BA", "ZZ", "AAA"]
    for bad in ("", "a", "AAAA", "A1"):
        with pytest.raises(ValueError):
            col_to_index(bad)
    with pytest.raises(ValueError):
        index_to_col(0)


def test_parse_and_format():
    assert parse_ref("B12") == ("B", 12)
    assert format_ref("AA", 3) == "AA3"
    for bad in ("B0", "b1", "1B", "B", "B01"):
        with pytest.raises(ValueError):
            parse_ref(bad)


def test_shift_ref():
    assert shift_ref("B2", 1, 1) == "C3"
    assert shift_ref("Z9", 0, 1) == "AA9"
    assert shift_ref("B2", -2, 0) == "#REF!"
    assert shift_ref("B2", 0, -2) == "#REF!"
    assert shift_ref("B2", -1, -1) == "A1"


def test_expand_range():
    assert expand_range("A1:B2") == ["A1", "B1", "A2", "B2"]
    assert expand_range("B2:A1") == expand_range("A1:B2")
    assert expand_range("C3:C3") == ["C3"]
    assert expand_range("Z1:AA1") == ["Z1", "AA1"]


def test_shift_formula_and_fill():
    assert shift_formula("=A1+B2*2", 1, 1) == "=B2+C3*2"
    assert shift_formula("=SUM(A1:A3)", 0, 1) == "=SUM(B1:B3)"
    assert shift_formula("=LOG10(A1)", 2, 0) == "=LOG10(A3)"
    assert shift_formula("=SUM(A1:B2)", -1, 0) == "=SUM(#REF!)"
    assert shift_formula("=X1+1", 0, 0) == "=X1+1"
    assert fill_down("=A1*2", 3) == ["=A1*2", "=A2*2", "=A3*2"]
    assert fill_down("=A1", 0) == [] and fill_down("=A1", -2) == []
