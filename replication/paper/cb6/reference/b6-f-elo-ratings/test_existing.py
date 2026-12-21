import pytest

from elo import expected, leaderboard, run, score_of, update


def test_expected():
    assert expected(1000, 1000) == pytest.approx(0.5)
    assert expected(1400, 1000) == pytest.approx(10 / 11)
    assert expected(1000, 1400) == pytest.approx(1 / 11)


def test_update_zero_sum():
    na, nb = update(1000, 1000, 1.0)
    assert (na, nb) == (pytest.approx(1016.0), pytest.approx(984.0))
    na, nb = update(1000, 1000, 0.5)
    assert (na, nb) == (pytest.approx(1000.0), pytest.approx(1000.0))
    na, nb = update(1200, 1000, 0.0, k=20)
    assert na + nb == pytest.approx(2200.0)


def test_run_and_validation():
    r = run([("a", "b", "a"), ("b", "c", "draw")])
    assert list(r) == ["a", "b", "c"]
    assert r["a"] == pytest.approx(1016.0)
    assert r["b"] + r["c"] + r["a"] == pytest.approx(3000.0)
    with pytest.raises(ValueError):
        run([("a", "a", "draw")])
    with pytest.raises(ValueError):
        run([("a", "b", "win")])
    assert run([]) == {}
    assert score_of("draw") == 0.5


def test_leaderboard():
    assert leaderboard({"x": 1000.5, "y": 1000.49, "z": 1000.5}) == [("x", 1001), ("z", 1001), ("y", 1000)]
    assert leaderboard({"x": 10, "y": 20}, n=1) == [("y", 20)]
    assert leaderboard({"x": 10}, n=0) == []
