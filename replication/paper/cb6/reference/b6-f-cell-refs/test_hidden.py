import pytest

import cellrefs as m
from cellrefs import expand_range, fill_down, format_ref, parse_ref, shift_formula, shift_ref


def test_parse_ref_accepts_markers():
    for ref in ("B12", "$B12", "B$12", "$B$12"):
        assert parse_ref(ref) == ("B", 12)
    assert m.parse_ref_abs("B12") == (False, "B", False, 12)
    assert m.parse_ref_abs("$B12") == (True, "B", False, 12)
    assert m.parse_ref_abs("B$12") == (False, "B", True, 12)
    assert m.parse_ref_abs("$AA$3") == (True, "AA", True, 3)
    for bad in ("$$B1", "B$$1", "$B", "B$0", "B1$", "$b1"):
        with pytest.raises(ValueError):
            parse_ref(bad)


def test_format_ref_with_markers():
    assert format_ref("B", 3) == "B3"
    assert format_ref("B", 3, True, False) == "$B3"
    assert format_ref("B", 3, False, True) == "B$3"
    assert format_ref("B", 3, col_abs=True, row_abs=True) == "$B$3"


def test_shift_ref_absolute_parts_fixed():
    assert shift_ref("B2", 1, 1) == "C3"
    assert shift_ref("$B2", 1, 1) == "$B3"
    assert shift_ref("B$2", 1, 1) == "C$2"
    assert shift_ref("$B$2", 5, 5) == "$B$2"
    assert shift_ref("$B$2", -9, -9) == "$B$2"                # nothing shifts, so nothing goes out of range
    assert shift_ref("$A1", 0, -1) == "$A1"
    assert shift_ref("A$1", -1, 0) == "A$1"
    assert shift_ref("A1", 0, -1) == "#REF!"


def test_shift_ref_bounds():
    assert shift_ref("B2", 1, 1, max_col=3, max_row=3) == "C3"
    assert shift_ref("B2", 2, 0, max_row=3) == "#REF!"
    assert shift_ref("B2", 1, 0, max_row=3) == "B3"
    assert shift_ref("B2", 0, 2, max_col=3) == "#REF!"
    assert shift_ref("B2", 0, 1, max_col=3) == "C2"
    assert shift_ref("$C$5", 1, 1, max_col=2, max_row=4) == "#REF!"     # final coordinates are checked
    assert shift_ref("ZZZ1", 0, 1) == "#REF!"
    assert shift_ref("ZZ1", 0, 1) == "AAA1"


def test_expand_range_with_markers():
    assert expand_range("$A$1:B2") == ["A1", "B1", "A2", "B2"]
    assert expand_range("B$2:$A1") == ["A1", "B1", "A2", "B2"]


def test_shift_formula_absolute_and_ranges():
    assert shift_formula("=$A$1+B2", 1, 1) == "=$A$1+C3"
    assert shift_formula("=SUM($A1:A$3)", 2, 1) == "=SUM($A3:B$3)"
    assert shift_formula("=B2*$C$1", 1, 0) == "=B3*$C$1"
    assert shift_formula("=SUM($A$1:B2)", -2, 0) == "=SUM(#REF!)"       # range with a #REF! end collapses
    assert shift_formula("=SUM($A$1:$B$2)", -5, -5) == "=SUM($A$1:$B$2)"


def test_shift_formula_skips_strings():
    assert shift_formula('=IF(A1="A1",B1,"x C3 y")', 1, 0) == '=IF(A2="A1",B2,"x C3 y")'
    assert shift_formula('="A1"&A1', 0, 1) == '="A1"&B1'
    assert shift_formula('=A1&"unterminated A1', 1, 0) == '=A2&"unterminated A1'
    assert shift_formula('=""&A1', 1, 0) == '=""&A2'
    assert shift_formula('="a""b"&A1', 1, 0) == '="a""b"&A2'


def test_shift_formula_token_rules_and_bounds():
    assert shift_formula("=LOG10(A1)+SUM(B1:B2)", 1, 0) == "=LOG10(A2)+SUM(B2:B3)"
    assert shift_formula("=X_A1+AA1B+A1", 1, 0) == "=X_A1+AA1B+A2"
    assert shift_formula("=A1+B2", 1, 1, max_col=2, max_row=2) == "=B2+#REF!"
    assert shift_formula("=SUM(A1:B2)", 1, 0, max_row=2) == "=SUM(#REF!)"
    assert shift_formula("=SUM(A1:B2)", 1, 0, max_row=3) == "=SUM(A2:B3)"


def test_fill_down_and_right():
    assert fill_down("=$A1*B$1", 3) == ["=$A1*B$1", "=$A2*B$1", "=$A3*B$1"]
    assert fill_down("=A1", 3, max_row=2) == ["=A1", "=A2", "=#REF!"]
    assert m.fill_right("=A1*$B$1", 3) == ["=A1*$B$1", "=B1*$B$1", "=C1*$B$1"]
    assert m.fill_right("=Y1", 4, max_col=26) == ["=Y1", "=Z1", "=#REF!", "=#REF!"]
    assert m.fill_right("=A1", 0) == [] and m.fill_right("=A1", -1) == []
    assert fill_down("=A1", 0) == []


def test_refs_in():
    assert m.refs_in("=SUM($A$1:B2)+LOG10(C3)*$D4") == ["$A$1:B2", "C3", "$D4"]
    assert m.refs_in("=LOG10(1)+A1") == ["A1"]
    assert m.refs_in('=IF(A1="B2",C3,"D4")') == ["A1", "C3"]
    assert m.refs_in("=X_A1+AA1B+Z9") == ["Z9"]
    assert m.refs_in("=1+2") == []
    assert m.refs_in('="open A1') == []
