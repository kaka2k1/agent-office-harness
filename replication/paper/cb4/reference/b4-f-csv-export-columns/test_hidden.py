import os

import pytest

from export import columns_of, export_many, to_csv, write_csv

ROWS = [
    {"id": 1, "name": "Ann", "note": "hi, there", "age": 30},
    {"id": 2, "name": 'Bo "B"', "age": None, "extra": 5},
    {"id": 3, "name": "Cy"},
]


def test_default_unchanged():
    assert to_csv(ROWS).splitlines()[0] == "id,name,note,age,extra"
    assert columns_of(ROWS) == ["id", "name", "note", "age", "extra"]
    assert to_csv([]) == ""


def test_select_and_order():
    assert to_csv(ROWS, columns=["name", "id"]) == 'name,id\nAnn,1\n"Bo ""B""",2\nCy,3\n'
    assert columns_of(ROWS, ["age", "id"]) == ["age", "id"]


def test_missing_and_none_cells_are_empty():
    assert to_csv(ROWS, columns=["id", "age", "extra"]) == "id,age,extra\n1,30,\n2,,5\n3,,\n"


def test_rename_headers_after_selection():
    out = to_csv(ROWS, columns=["name", "id"], rename={"id": "ID", "name": "Full name"})
    assert out.splitlines()[0] == "Full name,ID"
    assert out.splitlines()[1] == "Ann,1"


def test_rename_ignored_for_unselected_and_applies_to_all_when_no_columns():
    out = to_csv(ROWS, columns=["id"], rename={"name": "N", "zzz": "Z"})
    assert out == "id\n1\n2\n3\n"
    out = to_csv(ROWS, rename={"id": "ID", "extra": "Extra"})
    assert out.splitlines()[0] == "ID,name,note,age,Extra"


def test_rename_label_is_quoted():
    out = to_csv(ROWS, columns=["id", "name"], rename={"name": "Tên, đầy đủ", "id": 'The "id"'})
    assert out.splitlines()[0] == '"The ""id""","Tên, đầy đủ"'


def test_selection_uses_original_names_not_labels():
    with pytest.raises(ValueError):
        to_csv(ROWS, columns=["ID"], rename={"id": "ID"})


def test_value_errors():
    with pytest.raises(ValueError):
        to_csv(ROWS, columns=[])
    with pytest.raises(ValueError):
        to_csv(ROWS, columns=["id", "id"])
    with pytest.raises(ValueError):
        to_csv(ROWS, columns=["id", "nope"])
    with pytest.raises(ValueError):
        columns_of(ROWS, ["nope"])
    with pytest.raises(ValueError):
        to_csv(ROWS, columns=["id", "name"], rename={"id": "x", "name": "x"})
    with pytest.raises(ValueError):
        to_csv(ROWS, columns=["id", "name"], rename={"id": "name"})
    with pytest.raises(ValueError):
        to_csv([], columns=[])
    with pytest.raises(ValueError):
        to_csv([], columns=["a", "b"], rename={"a": "b"})


def test_empty_rows_with_columns_gives_header_only():
    assert to_csv([], columns=["a", "b"]) == "a,b\n"
    assert to_csv([], columns=["a", "b"], rename={"a": "A"}) == "A,b\n"
    assert columns_of([], ["anything"]) == ["anything"]


def test_write_csv(tmp_path):
    p = tmp_path / "x.csv"
    n = write_csv(ROWS, str(p), columns=["id", "name"], rename={"id": "#"})
    assert n == 3
    assert p.read_bytes().decode("utf-8") == '#,name\n1,Ann\n2,"Bo ""B"""\n3,Cy\n'
    q = tmp_path / "y.csv"
    assert write_csv([], str(q), columns=["a"]) == 0
    assert q.read_text(encoding="utf-8") == "a\n"
    assert write_csv(ROWS, str(tmp_path / "z.csv")) == 3


def test_export_many_per_dataset_options(tmp_path):
    d = str(tmp_path / "sub" / "out")
    data = {"people": ROWS, "orders": [{"sku": "A", "qty": 2, "price": 5}]}
    paths = export_many(data, d,
                        columns={"people": ["id", "name"]},
                        rename={"orders": {"qty": "Quantity"}, "people": {"id": "ID"}})
    assert [os.path.basename(p) for p in paths] == ["orders.csv", "people.csv"]
    assert open(paths[0], encoding="utf-8").read() == "sku,Quantity,price\nA,2,5\n"
    assert open(paths[1], encoding="utf-8").read() == 'ID,name\n1,Ann\n2,"Bo ""B"""\n3,Cy\n'
    paths2 = export_many({"a": [{"x": 1}]}, str(tmp_path / "plain"))
    assert open(paths2[0], encoding="utf-8").read() == "x\n1\n"
