import pytest

from treeview import count, depth, from_paths, parse_indented, render

TREE = {"src": {"main.py": {}, "lib": {"util.py": {}, "Core.py": {}}}, "README": {}, "docs": {"a.md": {}}}


def test_render_basic_sorted():
    expected = "\n".join([
        "docs",
        "└── a.md",
        "README",
        "src",
        "├── Core.py",
        "├── lib",
        "│   ├── Core.py",
        "│   └── util.py",
        "└── main.py",
    ])
    t = {"src": {"main.py": {}, "lib": {"util.py": {}, "Core.py": {}}, "Core.py": {}}, "README": {}, "docs": {"a.md": {}}}
    assert render(t) == expected
    assert render({"a": {}}) == "a"


def test_render_sort_case_insensitive_with_tiebreak():
    t = {"b": {}, "B": {}, "a": {}, "C": {}}
    assert render(t) == "a\nB\nb\nC"
    assert render(t, sort=False) == "b\nB\na\nC"


def test_render_connectors_and_continuation_prefixes():
    t = {"r": {"a": {"a1": {}, "a2": {"deep": {}}}, "b": {"b1": {}}, "c": {}}}
    lines = render(t).split("\n")
    assert lines == [
        "r",
        "├── a",
        "│   ├── a1",
        "│   └── a2",
        "│       └── deep",
        "├── b",
        "│   └── b1",
        "└── c",
    ]
    t2 = {"r": {"x": {"y": {"z": {}}}}}
    assert render(t2) == "r\n└── x\n    └── y\n        └── z"


def test_render_unsorted_keeps_insertion_order_and_none_means_leaf():
    t = {"z": {"k2": None, "k1": {}}, "a": None}
    assert render(t, sort=False) == "z\n├── k2\n└── k1\na"
    assert render(t) == "a\nz\n├── k1\n└── k2"
    assert render({}) == ""
    assert not render(TREE).endswith("\n") and not any(l != l.rstrip() for l in render(TREE).split("\n"))


def test_render_max_depth_with_hidden_descendant_counts():
    t = {"src": {"main.py": {}, "lib": {"util.py": {}, "core": {"x.py": {}, "y.py": {}}}}, "README": {}}
    assert render(t, max_depth=1) == "README\nsrc (+6)"
    assert render(t, max_depth=2) == "\n".join([
        "README",
        "src",
        "├── lib (+4)",
        "└── main.py",
    ])
    assert render(t, max_depth=3) == "\n".join([
        "README",
        "src",
        "├── lib",
        "│   ├── core (+2)",
        "│   └── util.py",
        "└── main.py",
    ])
    assert render(t, max_depth=4) == render(t) == render(t, max_depth=99)
    for bad in (0, -1, 1.5, True):
        with pytest.raises(ValueError):
            render(t, max_depth=bad)


def test_render_very_deep_tree_no_recursion_error():
    t = {}
    cur = t
    for i in range(1500):
        cur["n%d" % i] = {}
        cur = cur["n%d" % i]
    out = render(t).split("\n")
    assert len(out) == 1500 and out[0] == "n0" and out[-1].endswith("n1499")
    assert count(t) == 1500 and depth(t) == 1500


def test_count_and_depth():
    assert count({}) == 0 and depth({}) == 0
    assert count({"a": {}}) == 1 and depth({"a": {}}) == 1
    assert count(TREE) == 8 and depth(TREE) == 3
    assert count({"a": None, "b": {"c": None}}) == 3 and depth({"a": None, "b": {"c": None}}) == 2


def test_parse_indented_basic():
    text = "src\n  main.py\n  lib\n    util.py\ndocs\n  a.md\n"
    assert parse_indented(text) == {"src": {"main.py": {}, "lib": {"util.py": {}}}, "docs": {"a.md": {}}}
    assert list(parse_indented(text)["src"]) == ["main.py", "lib"]
    assert parse_indented("") == {} and parse_indented("\n  \n\n") == {}
    assert parse_indented("a\nb") == {"a": {}, "b": {}}


def test_parse_indented_blank_lines_trailing_spaces_and_custom_indent():
    text = "a   \n\n    b\n        c  \n    d\n\ne\n"
    assert parse_indented(text, indent=4) == {"a": {"b": {"c": {}}, "d": {}}, "e": {}}
    assert parse_indented("a\n b\n  c", indent=1) == {"a": {"b": {"c": {}}}}
    assert parse_indented("a\n  b c\n") == {"a": {"b c": {}}}


@pytest.mark.parametrize("text,kw", [
    ("a\n\tb", {}),                 # tab
    ("a\n b", {}),                  # not a multiple of 2
    ("a\n      b", {}),             # jumps two levels
    ("  a\nb", {}),                 # first line indented
    ("a\n    b", {"indent": 2}),    # level 2 directly under level 0
    ("a\n  b\n  b", {}),            # duplicate siblings
    ("a\na", {}),                   # duplicate top-level names
    ("a\n  x\n    y\n  z\n      w", {}),  # jump from level 1 to level 3
])
def test_parse_indented_errors(text, kw):
    with pytest.raises(ValueError):
        parse_indented(text, **kw)


def test_parse_indented_same_name_in_different_parents_ok():
    assert parse_indented("a\n  x\nb\n  x") == {"a": {"x": {}}, "b": {"x": {}}}


def test_parse_then_render_roundtrip():
    text = "app\n  core\n    db.py\n    api.py\n  tests\n    t.py\nREADME\n"
    assert render(parse_indented(text), sort=False) == "\n".join([
        "app",
        "├── core",
        "│   ├── db.py",
        "│   └── api.py",
        "└── tests",
        "    └── t.py",
        "README",
    ])


def test_from_paths():
    assert from_paths(["a/b/c.txt", "a/d.txt", "e"]) == {"a": {"b": {"c.txt": {}}, "d.txt": {}}, "e": {}}
    assert from_paths(["a", "a/b"]) == {"a": {"b": {}}}
    assert from_paths(["a/b", "a"]) == {"a": {"b": {}}}
    assert from_paths(["/a//b/", "", "/", "a/b"]) == {"a": {"b": {}}}
    assert from_paths([]) == {}
    assert from_paths(["x\\y", "x\\z"], sep="\\") == {"x": {"y": {}, "z": {}}}
    assert list(from_paths(["b", "a", "b/c"])) == ["b", "a"]
    with pytest.raises(ValueError):
        from_paths(["a"], sep="")
