import pytest

from mdtable import extract_tables, parse_table, to_records

BASIC = """
| Name | Qty | Note |
|:-----|----:|:----:|
| bolt | 10  | zinc |
| nut  | 250 |      |
"""


def test_parse_basic_with_alignment():
    t = parse_table(BASIC)
    assert t["headers"] == ["Name", "Qty", "Note"]
    assert t["align"] == ["left", "right", "center"]
    assert t["rows"] == [["bolt", "10", "zinc"], ["nut", "250", ""]]


def test_alignment_none_and_minimal_separators():
    t = parse_table("a | b | c\n- | :- | -:\n1|2|3")
    assert t["align"] == [None, "left", "right"]
    assert t["rows"] == [["1", "2", "3"]]
    assert parse_table("a|b\n:-:|---\nx|y")["align"] == ["center", None]


def test_pipes_optional_on_each_side():
    t = parse_table("| a | b\n--|--\nx | y |\n| p | q")
    assert t["headers"] == ["a", "b"]
    assert t["rows"] == [["x", "y"], ["p", "q"]]


def test_escaped_pipe_stays_in_cell():
    t = parse_table("| expr | meaning |\n|---|---|\n| a \\| b | or |\n| x\\|\\|y | double |")
    assert t["rows"] == [["a | b", "or"], ["x||y", "double"]]


def test_escaped_pipe_at_end_of_row_is_content_not_a_border():
    t = parse_table("| a | b |\n|---|---|\n| 1 | two\\|")
    assert t["rows"] == [["1", "two|"]]


def test_ragged_rows_padded_and_truncated():
    t = parse_table("| a | b | c |\n|---|---|---|\n| 1 |\n| 1 | 2 | 3 | 4 | 5 |\n| 1 | 2 |")
    assert t["rows"] == [["1", "", ""], ["1", "2", "3"], ["1", "2", ""]]


def test_blank_lines_ignored_and_header_only_table():
    t = parse_table("\n\n| a | b |\n|---|---|\n\n   \n")
    assert t == {"headers": ["a", "b"], "align": [None, None], "rows": []}


@pytest.mark.parametrize("text", [
    "",
    "| a | b |",
    "| a | b |\n| c | d |",                   # second line is not a separator
    "| a | b |\n|---|---|---|",               # column count mismatch
    "| a | b |\n|--- | -- x|",
    "| a | b |\n|:|---|",                      # a separator cell needs at least one dash
])
def test_parse_errors(text):
    with pytest.raises(ValueError):
        parse_table(text)


def test_empty_header_cells_allowed():
    t = parse_table("| | b |\n|---|---|\n| 1 | 2 |")
    assert t["headers"] == ["", "b"]


DOC = """# Report

Intro text with a | pipe but no table.

| id | name |
|---|---|
| 1 | one |
| 2 | two |

Some paragraph.

```
| fenced | table |
|---|---|
| 9 | 9 |
```

x | y
:-|-:
1 | 2
trailing text with | pipe
| z |
| p | q |

| lonely | header |
| not | separator |
"""


def test_extract_tables_from_document():
    tables = extract_tables(DOC)
    assert len(tables) == 2
    assert tables[0] == {"headers": ["id", "name"], "align": [None, None], "rows": [["1", "one"], ["2", "two"]]}
    assert tables[1]["headers"] == ["x", "y"]
    assert tables[1]["align"] == ["left", "right"]
    # a table continues over following lines that contain an unescaped pipe, up to a blank line
    assert tables[1]["rows"] == [["1", "2"], ["trailing text with", "pipe"], ["z", ""], ["p", "q"]]


def test_extract_tables_none_and_mismatched_separator_not_a_table():
    assert extract_tables("") == []
    assert extract_tables("just text\nmore text") == []
    assert extract_tables("| a | b |\n|---|\n| 1 | 2 |") == []


def test_extract_tables_ignores_fences_and_resumes_after_them():
    text = "```\n| a | b |\n|---|---|\n```\n| c | d |\n|---|---|\n| 1 | 2 |"
    got = extract_tables(text)
    assert [t["headers"] for t in got] == [["c", "d"]]


def test_extract_two_adjacent_tables_separated_by_blank_line():
    text = "| a |\n|---|\n| 1 |\n\n| b |\n|---|\n| 2 |\n"
    got = extract_tables(text)
    assert [t["headers"] for t in got] == [["a"], ["b"]]
    assert got[1]["rows"] == [["2"]]


def test_to_records():
    t = parse_table(BASIC)
    assert to_records(t) == [
        {"Name": "bolt", "Qty": "10", "Note": "zinc"},
        {"Name": "nut", "Qty": "250", "Note": ""},
    ]


def test_to_records_names_for_empty_and_duplicate_headers():
    t = parse_table("| | a | a | | a |\n|---|---|---|---|---|\n| 1 | 2 | 3 | 4 | 5 |")
    assert to_records(t) == [{"col1": "1", "a": "2", "a_2": "3", "col4": "4", "a_3": "5"}]
    assert to_records({"headers": ["h"], "align": [None], "rows": []}) == []
