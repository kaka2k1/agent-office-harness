import os

from export import columns_of, export_many, quote, to_csv, write_csv

ROWS = [{"id": 1, "name": "Ann", "note": "hi, there"}, {"id": 2, "name": 'Bo "B"', "extra": 5}]


def test_quote():
    assert quote(None) == ""
    assert quote(5) == "5"
    assert quote("a,b") == '"a,b"'
    assert quote('say "x"') == '"say ""x"""'
    assert quote("l1\nl2") == '"l1\nl2"'


def test_columns_of():
    assert columns_of(ROWS) == ["id", "name", "note", "extra"]
    assert columns_of([]) == []


def test_to_csv():
    assert to_csv(ROWS) == 'id,name,note,extra\n1,Ann,"hi, there",\n2,"Bo ""B""",,5\n'
    assert to_csv([]) == ""


def test_write_csv(tmp_path):
    p = tmp_path / "o.csv"
    assert write_csv(ROWS, str(p)) == 2
    assert p.read_text(encoding="utf-8") == to_csv(ROWS)


def test_export_many(tmp_path):
    d = str(tmp_path / "out")
    paths = export_many({"b": [{"x": 1}], "a": [{"y": 2}, {"y": 3}]}, d)
    assert [os.path.basename(p) for p in paths] == ["a.csv", "b.csv"]
    assert open(paths[0], encoding="utf-8").read() == "y\n2\n3\n"
