import pytest

import standings as m
from standings import format_table, leader, positions, table

M = [
    ("red", "blue", 2, 1),
    ("green", "red", 0, 0),
    ("blue", "green", 3, 0),
    ("red", "green", 1, 1),
]


def names(t):
    return [r["team"] for r in t]


def pts(t):
    return {r["team"]: r["pts"] for r in t}


def test_points_values():
    assert pts(table(M, win_pts=2, draw_pts=1)) == {"red": 4, "blue": 2, "green": 2}
    assert pts(table(M, 3, 0)) == {"red": 3, "blue": 3, "green": 0}
    red = [r for r in table(M, 3, 0) if r["team"] == "red"][0]
    assert (red["won"], red["drawn"], red["lost"], red["gd"]) == (1, 2, 0, 1)


def test_points_change_order():
    ms = [("a", "b", 1, 1), ("a", "c", 1, 1), ("b", "c", 2, 0)]
    assert names(table(ms)) == ["b", "a", "c"]                      # 4, 2, 1
    assert names(table(ms, win_pts=3, draw_pts=3)) == ["b", "a", "c"]  # b 6 (gd +2), a 6 (gd 0), c 3
    assert names(table(ms, win_pts=1, draw_pts=3)) == ["a", "b", "c"]  # a 6, b 4, c 3


def test_extra_teams():
    t = table(M, teams=["zed", "red", "amy"])
    assert names(t) == ["red", "blue", "green", "amy", "zed"]
    amy = [r for r in t if r["team"] == "amy"][0]
    assert amy == {"team": "amy", "played": 0, "won": 0, "drawn": 0, "lost": 0, "gf": 0, "ga": 0, "gd": 0, "pts": 0}
    assert names(table([], teams=["b", "a"])) == ["a", "b"]
    assert leader([], teams=["q"]) == "q"
    assert leader([]) is None
    assert positions(M, teams=["amy"])["amy"] == 4


def test_deductions():
    t = table(M, deductions={"red": 3, "ghost": 9})
    assert pts(t) == {"red": 2, "blue": 3, "green": 2}
    assert names(t) == ["blue", "red", "green"]     # red/green tie on 2: red gd +1 beats green -3
    assert pts(table(M, deductions={"green": 5}))["green"] == -3
    assert positions(M, deductions={"red": 3}) == {"blue": 1, "red": 2, "green": 3}
    assert [r for r in t if r["team"] == "red"][0]["gd"] == 1     # gd unaffected
    assert "ghost" not in names(t)


def test_h2h_beats_overall_gd():
    # a and b tie on 4 pts; a has the better overall gd but b won the direct match.
    ms = [("a", "b", 0, 1), ("a", "c", 9, 0), ("b", "c", 0, 3), ("a", "d", 0, 0), ("b", "d", 0, 0)]
    t = table(ms)
    assert pts(t) == {"a": 4, "b": 4, "c": 3, "d": 2}
    assert names(t)[:2] == ["a", "b"]
    assert names(table(ms, h2h=True))[:2] == ["b", "a"]
    assert names(table(ms, h2h=False))[:2] == ["a", "b"]
    assert positions(ms, h2h=True)["b"] == 1
    assert leader(ms, h2h=True) == "b"


def test_h2h_three_way_mini_league():
    # a, c, d tie on 4 pts. mini-league among a,c,d: c 4 pts, d 4 pts, a 0 pts (a has the best overall gd, still last)
    ms = [("a", "b", 3, 0), ("b", "c", 1, 0), ("c", "a", 1, 0), ("a", "d", 0, 1),
          ("b", "d", 1, 0), ("c", "d", 0, 0), ("x", "a", 0, 0)]
    plain = table(ms)
    assert names(plain) == ["b", "a", "c", "d", "x"]
    assert names(table(ms, h2h=True)) == ["b", "c", "d", "a", "x"]


def test_h2h_cycle_falls_back_to_overall():
    ms = [("a", "b", 1, 0), ("b", "c", 1, 0), ("c", "a", 1, 0), ("a", "x", 4, 0), ("b", "x", 3, 0), ("c", "x", 2, 0)]
    assert names(table(ms, h2h=True))[:3] == ["a", "b", "c"]
    ms2 = ms[:5] + [("c", "x", 20, 0)]
    assert names(table(ms2, h2h=True))[:3] == ["c", "a", "b"]


def test_h2h_with_deductions_and_custom_points():
    ms = [("a", "b", 0, 1), ("a", "c", 6, 0), ("b", "c", 0, 0), ("c", "d", 0, 0)]
    # a: L,W = 3 ; b: W,D = 4 ; c: L,D,D = 2 ; d: D = 1
    assert names(table(ms))[:2] == ["b", "a"]
    t = table(ms, deductions={"b": 1})              # b 3, a 3 tie; overall gd a +5 vs b +1
    assert pts(t)["a"] == pts(t)["b"] == 3
    assert names(t)[:2] == ["a", "b"]
    t = table(ms, h2h=True, deductions={"b": 1})    # mini-league ignores deductions: b won the direct match
    assert names(t)[:2] == ["b", "a"]
    assert pts(t)["b"] == 3
    # custom points also drive the mini-league: draws worth more than wins
    ms2 = [("a", "b", 1, 0), ("a", "c", 0, 0), ("b", "c", 0, 0), ("b", "d", 0, 0), ("a", "d", 5, 0)]
    # win 1 / draw 3: a: 1+3+1 = 5 ; b: 0+3+3 = 6 ; c: 6 ; d: 3
    t = table(ms2, win_pts=1, draw_pts=3, h2h=True)
    assert pts(t) == {"a": 5, "b": 6, "c": 6, "d": 3}
    assert names(t) == ["c", "b", "a", "d"]      # b/c mini-league level (one draw), overall gd c 0 > b -1


def test_h2h_no_ties_and_no_meeting():
    assert names(table(M, h2h=True)) == names(table(M))
    ms = [("a", "x", 3, 0), ("b", "y", 1, 0)]       # a and b tie on 3 pts, never met
    assert names(table(ms, h2h=True))[:2] == ["a", "b"]


def test_relegated_and_format():
    assert m.relegated(M, 1) == ["green"]
    assert m.relegated(M, 2) == ["green", "blue"]
    assert m.relegated(M, 0) == [] and m.relegated(M, -3) == []
    assert m.relegated(M, 10) == ["green", "blue", "red"]
    assert m.relegated(M, 1, deductions={"red": 9}) == ["red"]
    assert m.relegated(M, 1, teams=["zed"]) == ["zed"]
    assert format_table(M, deductions={"red": 3})[1] == "2. red P3 2pts GD+1"
    assert format_table(M, win_pts=2)[0] == "1. red P3 4pts GD+1"
    with pytest.raises(ValueError):
        positions([("a", "a", 0, 0)], h2h=True)
