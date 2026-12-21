import pytest

import elo as m
from elo import expected, leaderboard, run, update


def test_update_kb_and_home_adv():
    na, nb = update(1000, 1000, 1.0, k=32, kb=16)
    assert na == pytest.approx(1016.0)
    assert nb == pytest.approx(992.0)
    na, nb = update(1000, 1000, 1.0, k=32, kb=None)
    assert nb == pytest.approx(984.0)
    ea = expected(1100, 1000)
    na, nb = update(1000, 1000, 1.0, k=32, home_adv=100)
    assert na == pytest.approx(1000 + 32 * (1 - ea))
    assert nb == pytest.approx(1000 - 32 * (1 - ea))
    assert na + nb == pytest.approx(2000.0)


def test_home_adv_does_not_change_stored_rating_on_draw():
    na, nb = update(1000, 1000, 0.5, home_adv=200)
    assert na < 1000 < nb
    assert na + nb == pytest.approx(2000.0)
    # a draw with home advantage hurts the home side
    ea = expected(1200, 1000)
    assert na == pytest.approx(1000 + 32 * (0.5 - ea))


def test_floor_clamps_both_sides():
    na, nb = update(1000, 1000, 1.0, floor=990)
    assert na == pytest.approx(1016.0) and nb == pytest.approx(990.0)
    na, nb = update(50, 60, 1.0, floor=100)
    assert na == 100 and nb == 100            # winner is raised to the floor too
    assert update(1000, 1000, 1.0, floor=None)[1] == pytest.approx(984.0)
    na, nb = update(1000, 1000, 1.0, floor=0)
    assert nb == pytest.approx(984.0)


def test_run_default_unchanged():
    r = run([("a", "b", "a"), ("b", "c", "draw")])
    assert r["a"] == pytest.approx(1016.0)
    assert sum(r.values()) == pytest.approx(3000.0)


def test_provisional_k_counts_games_before_the_current_one():
    games = [("a", "b", "a"), ("a", "b", "a"), ("a", "b", "a")]
    r = run(games, k=10, provisional_games=2, provisional_k=40)
    # game 1: both provisional (K=40): a +20 -> 1020, b 980
    ea2 = expected(1020, 980)
    a2 = 1020 + 40 * (1 - ea2)          # game 2: both have 1 game played (<2) -> still provisional
    b2 = 980 - 40 * (1 - ea2)
    ea3 = expected(a2, b2)
    a3 = a2 + 10 * (1 - ea3)            # game 3: both have 2 games -> K = 10
    b3 = b2 - 10 * (1 - ea3)
    assert r["a"] == pytest.approx(a3) and r["b"] == pytest.approx(b3)


def test_provisional_is_per_player():
    games = [("old1", "old2", "draw"), ("old1", "old2", "draw"), ("old1", "new", "a")]
    h = m.history(games, k=10, provisional_games=2, provisional_k=50)
    # third game: old1 has 2 games (K=10), new has 0 games (K=50)
    ea = expected(h[1]["ra"], 1000.0)
    assert h[2]["ra"] == pytest.approx(h[1]["ra"] + 10 * (1 - ea))
    assert h[2]["rb"] == pytest.approx(1000.0 - 50 * (1 - ea))


def test_provisional_k_none_or_zero_games_ignored():
    games = [("a", "b", "a"), ("b", "a", "b")]
    base = run(games, k=20)
    assert run(games, k=20, provisional_games=5, provisional_k=None) == base
    assert run(games, k=20, provisional_games=0, provisional_k=99) == base


def test_run_home_adv_and_floor():
    r = run([("a", "b", "a")], home_adv=100)
    ea = expected(1100, 1000)
    assert r["a"] == pytest.approx(1000 + 32 * (1 - ea))
    r = run([("a", "b", "b")] * 3, initial=100, floor=95, k=32)
    assert r["a"] == 95 and r["b"] > 100
    r = run([("a", "b", "draw")], initial=10, floor=50)
    assert r == {"a": 50, "b": 50}


def test_history_structure_and_errors():
    h = m.history([("x", "y", "a"), ("y", "z", "b"), ("x", "z", "draw")])
    assert [(d["a"], d["b"]) for d in h] == [("x", "y"), ("y", "z"), ("x", "z")]
    assert set(h[0]) == {"a", "b", "ra", "rb"}
    assert h[0]["ra"] == pytest.approx(1016.0) and h[0]["rb"] == pytest.approx(984.0)
    final = run([("x", "y", "a"), ("y", "z", "b"), ("x", "z", "draw")])
    assert final["x"] == pytest.approx(h[2]["ra"]) and final["z"] == pytest.approx(h[2]["rb"])
    assert m.history([]) == []
    with pytest.raises(ValueError):
        m.history([("a", "a", "draw")])
    with pytest.raises(ValueError):
        m.history([("a", "b", "oops")])


def test_leaderboard_after_run():
    r = run([("a", "b", "a")], k=40)
    assert leaderboard(r) == [("a", 1020), ("b", 980)]
