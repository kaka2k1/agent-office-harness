import copy

import pytest

from jsonpath import delete, get, parse_path, set_value

DOC = {
    "a": {"b": [10, 20, {"c": "x"}], "0": "zero-key"},
    "list": [[1, 2], [3, 4]],
    "x.y": 5,
    "n": None,
    "k-1": {"_u": 1},
}


def test_parse_path_forms():
    assert parse_path("a.b[2].c") == ["a", "b", 2, "c"]
    assert parse_path("$") == []
    assert parse_path("$.a") == ["a"]
    assert parse_path("[0].x") == [0, "x"]
    assert parse_path("$[1][-1]") == [1, -1]
    assert parse_path("k-1._u") == ["k-1", "_u"]
    assert parse_path("a['x.y'].z") == ["a", "x.y", "z"]
    assert parse_path('a["q w"]') == ["a", "q w"]
    assert parse_path("a.0") == ["a", "0"]          # a dotted digit is a key, not an index


def test_parse_path_errors():
    for bad in ["", "a..b", "a.", ".a", "a[x]", "a[0", "a b", "$a", "a[0]b", "a.[0]", "[ 0]", "a['x", "a[]", "a[1.5]", "!"]:
        with pytest.raises(ValueError):
            parse_path(bad)
    with pytest.raises(ValueError):
        parse_path(None)
    with pytest.raises(ValueError):
        parse_path(5)


def test_get_basic_and_default():
    assert get(DOC, "a.b[2].c") == "x"
    assert get(DOC, "a.b[0]") == 10
    assert get(DOC, "list[1][0]") == 3
    assert get(DOC, "$") is DOC
    assert get(DOC, "['x.y']") == 5
    assert get(DOC, "k-1._u") == 1
    assert get(DOC, "a.zzz") is None
    assert get(DOC, "a.zzz", "dflt") == "dflt"
    assert get(DOC, "a.b[9]", 0) == 0
    assert get(DOC, "n") is None
    assert get(DOC, "n", "dflt") is None          # present key with value None is found


def test_get_negative_index_and_type_mismatch():
    assert get(DOC, "a.b[-1].c") == "x"
    assert get(DOC, "a.b[-3]") == 10
    assert get(DOC, "a.b[-4]", "d") == "d"
    assert get(DOC, "a.b.0", "d") == "d"           # key "0" on a list is not an index
    assert get(DOC, "a.0") == "zero-key"           # but on a dict it is a key
    assert get(DOC, "a[0]", "d") == "d"            # index on a dict
    assert get(DOC, "x.y", "d") == "d"             # no such nested key: "x" does not exist
    assert get([5, 6], "[1]") == 6
    assert get(5, "a", "d") == "d"


def test_set_existing_and_new_keys():
    d = copy.deepcopy(DOC)
    assert set_value(d, "a.b[1]", 99) is d
    assert d["a"]["b"][1] == 99
    set_value(d, "new", 1)
    assert d["new"] == 1
    set_value(d, "a.b[-1].c", "y")
    assert d["a"]["b"][2]["c"] == "y"
    set_value(d, "['x.y']", 6)
    assert d["x.y"] == 6


def test_set_creates_intermediate_containers():
    d = {}
    set_value(d, "a.b.c", 1)
    assert d == {"a": {"b": {"c": 1}}}
    d = {}
    set_value(d, "a[0].b", 2)
    assert d == {"a": [{"b": 2}]}
    d = {}
    set_value(d, "m[0][1]", "z")
    assert d == {"m": [[None, "z"]]}
    d = {"n": None}
    set_value(d, "n.k", 1)                          # None is replaced by a new container
    assert d == {"n": {"k": 1}}


def test_set_list_padding_and_append():
    d = {"l": [1, 2]}
    set_value(d, "l[2]", 3)                         # index == len appends
    assert d["l"] == [1, 2, 3]
    set_value(d, "l[5]", 6)                         # beyond len pads with None
    assert d["l"] == [1, 2, 3, None, None, 6]
    set_value(d, "l[4].k", 1)                       # padded None slot becomes a dict
    assert d["l"][4] == {"k": 1}
    root = []
    set_value(root, "[1].a", 5)
    assert root == [None, {"a": 5}]


def test_set_errors():
    d = {"s": "text", "l": [1], "o": {"k": 1}}
    with pytest.raises(TypeError):
        set_value(d, "s.k", 1)                      # string is not a dict
    with pytest.raises(TypeError):
        set_value(d, "l.k", 1)                      # key on a list
    with pytest.raises(TypeError):
        set_value(d, "o[0]", 1)                     # index on a dict
    with pytest.raises(TypeError):
        set_value(d, "[0]", 1)                      # root is a dict, path starts with an index
    with pytest.raises(TypeError):
        set_value([], "a", 1)
    with pytest.raises(IndexError):
        set_value(d, "l[-2]", 1)
    with pytest.raises(ValueError):
        set_value(d, "$", 1)
    with pytest.raises(ValueError):
        set_value(d, "a..b", 1)


def test_delete_keys_and_list_items():
    d = copy.deepcopy(DOC)
    assert delete(d, "a.b[0]") is True
    assert d["a"]["b"] == [20, {"c": "x"}]            # remaining items shift left
    assert delete(d, "a.b[-1].c") is True
    assert d["a"]["b"] == [20, {}]
    assert delete(d, "x.y") is False                  # "x" does not exist
    assert delete(d, "['x.y']") is True
    assert "x.y" not in d
    assert delete(d, "a.0") is True and "0" not in d["a"]


def test_delete_missing_returns_false_without_change():
    d = copy.deepcopy(DOC)
    for p in ["zzz", "a.zzz", "a.b[7]", "a.b[-9]", "list[0][5]", "a.b.c", "list.k"]:
        assert delete(d, p) is False
    assert d == DOC
    with pytest.raises(ValueError):
        delete(d, "$")
    with pytest.raises(ValueError):
        delete(d, "a..")


def test_roundtrip_set_then_get_delete():
    d = {}
    for path, val in [("srv.host", "h1"), ("srv.ports[1]", 80), ("srv.tags[0].name", "t")]:
        set_value(d, path, val)
        assert get(d, path) == val
    assert d["srv"]["ports"] == [None, 80]
    assert delete(d, "srv.ports[0]") is True
    assert get(d, "srv.ports[0]") == 80
