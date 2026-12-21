import pytest

from linediff import apply, diff, hunks, render, stats


def test_identical_and_empty():
    assert diff(["a", "b"], ["a", "b"]) == [("=", "a"), ("=", "b")]
    assert diff([], []) == []
    assert diff([], ["x", "y"]) == [("+", "x"), ("+", "y")]
    assert diff(["x", "y"], []) == [("-", "x"), ("-", "y")]


def test_simple_edits():
    assert diff(["a", "b", "c"], ["a", "c"]) == [("=", "a"), ("-", "b"), ("=", "c")]
    assert diff(["a", "c"], ["a", "b", "c"]) == [("=", "a"), ("+", "b"), ("=", "c")]
    assert diff(["a", "b", "c"], ["a", "x", "c"]) == [("=", "a"), ("-", "b"), ("+", "x"), ("=", "c")]


def test_replace_puts_deletions_before_insertions():
    assert diff(["x"], ["y"]) == [("-", "x"), ("+", "y")]
    assert diff(["a", "b"], ["c", "d"]) == [("-", "a"), ("-", "b"), ("+", "c"), ("+", "d")]
    assert diff(["k", "a", "b", "z"], ["k", "c", "d", "z"]) == [
        ("=", "k"), ("-", "a"), ("-", "b"), ("+", "c"), ("+", "d"), ("=", "z")]


def test_lcs_is_minimal():
    a = list("ABCBDAB")
    b = list("BDCABA")
    ops = diff(a, b)
    assert stats(ops)["unchanged"] == 4              # LCS length
    assert apply(a, ops) == b
    assert [l for o, l in ops if o in "=-"] == a
    assert [l for o, l in ops if o in "=+"] == b


def test_tie_breaking_is_deterministic():
    # both "delete first" and "insert first" are valid minimal scripts; deletions win
    assert diff(["a", "b"], ["b", "a"]) == [("-", "a"), ("=", "b"), ("+", "a")]
    assert diff(["b", "a"], ["a", "b"]) == [("-", "b"), ("=", "a"), ("+", "b")]
    assert diff(["x", "y", "x"], ["y", "x", "y"]) == [("-", "x"), ("=", "y"), ("=", "x"), ("+", "y")]


def test_apply_roundtrip_and_errors():
    a = ["1", "2", "3", "4"]
    b = ["1", "3", "5", "4", "6"]
    ops = diff(a, b)
    assert apply(a, ops) == b
    with pytest.raises(ValueError):
        apply(["1", "2", "9", "4"], ops)
    with pytest.raises(ValueError):
        apply(["1", "2", "3"], ops)               # original too short
    with pytest.raises(ValueError):
        apply(a + ["extra"], ops)                 # original not fully covered
    with pytest.raises(ValueError):
        apply(a, [("?", "x")])
    assert apply([], [("+", "n")]) == ["n"]


def test_stats():
    ops = diff(["a", "b", "c"], ["a", "x", "y", "c", "d"])
    assert stats(ops) == {"added": 3, "removed": 1, "unchanged": 2}
    assert stats([]) == {"added": 0, "removed": 0, "unchanged": 0}


def numbered(n):
    return ["line%02d" % i for i in range(1, n + 1)]


def test_hunks_none_without_changes():
    a = numbered(5)
    assert hunks(diff(a, a)) == []
    assert hunks([]) == []


def test_single_hunk_with_context():
    a = numbered(20)
    b = list(a)
    b[9] = "CHANGED"          # line 10
    h = hunks(diff(a, b), context=2)
    assert len(h) == 1
    assert (h[0]["a_start"], h[0]["a_len"], h[0]["b_start"], h[0]["b_len"]) == (8, 5, 8, 5)
    assert h[0]["ops"] == [("=", "line08"), ("=", "line09"), ("-", "line10"), ("+", "CHANGED"),
                           ("=", "line11"), ("=", "line12")]


def test_context_clipped_at_file_edges():
    a = numbered(6)
    b = ["NEW"] + a[1:5] + ["LAST"]
    h = hunks(diff(a, b), context=3)
    assert len(h) == 1
    assert (h[0]["a_start"], h[0]["a_len"], h[0]["b_start"], h[0]["b_len"]) == (1, 6, 1, 6)
    h0 = hunks(diff(a, b), context=0)
    assert [(x["a_start"], x["a_len"], x["b_start"], x["b_len"]) for x in h0] == [(1, 1, 1, 1), (6, 1, 6, 1)]


def test_hunks_merge_when_gap_at_most_twice_context():
    a = numbered(30)
    b = list(a)
    b[4] = "X"      # line 5
    b[11] = "Y"     # line 12: 6 equal lines between (6..11)
    assert len(hunks(diff(a, b), context=3)) == 1     # gap 6 == 2*context -> merged
    assert len(hunks(diff(a, b), context=2)) == 2     # gap 6 > 4 -> separate
    two = hunks(diff(a, b), context=2)
    assert (two[0]["a_start"], two[0]["a_len"]) == (3, 5)
    assert (two[1]["a_start"], two[1]["a_len"]) == (10, 5)
    assert (two[1]["b_start"], two[1]["b_len"]) == (10, 5)


def test_zero_length_side_start_convention():
    a = ["a", "b", "c"]
    b = ["a", "NEW", "b", "c"]
    h = hunks(diff(a, b), context=0)
    assert len(h) == 1
    # pure insertion after line 1: a side is empty -> its start is the line BEFORE the hunk
    assert (h[0]["a_start"], h[0]["a_len"], h[0]["b_start"], h[0]["b_len"]) == (1, 0, 2, 1)
    h = hunks(diff(b, a), context=0)
    assert (h[0]["a_start"], h[0]["a_len"], h[0]["b_start"], h[0]["b_len"]) == (2, 1, 1, 0)
    h = hunks(diff([], ["x"]), context=3)
    assert (h[0]["a_start"], h[0]["a_len"], h[0]["b_start"], h[0]["b_len"]) == (0, 0, 1, 1)


def test_offsets_shift_after_earlier_hunks():
    a = numbered(40)
    b = list(a)
    b[2:2] = ["ins1", "ins2"]                      # grows by 2 near the top
    b[30] = "CHG"
    hs = hunks(diff(a, b), context=1)
    assert len(hs) == 2
    assert (hs[0]["a_start"], hs[0]["a_len"], hs[0]["b_start"], hs[0]["b_len"]) == (2, 2, 2, 4)
    assert hs[1]["a_start"] + 2 == hs[1]["b_start"]


def test_render_and_context_validation():
    a = ["a", "b", "c", "d"]
    b = ["a", "B", "c", "d"]
    text = render(hunks(diff(a, b), context=1))
    assert text == "@@ -1,3 +1,3 @@\n a\n-b\n+B\n c"
    assert render([]) == ""
    for bad in (-1, 1.5, True):
        with pytest.raises(ValueError):
            hunks([("+", "x")], context=bad)
