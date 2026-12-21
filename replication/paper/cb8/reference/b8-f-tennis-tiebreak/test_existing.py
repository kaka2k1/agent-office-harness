import pytest

import tennis as m


def G(seq):
    """Each character = a game won to love by that player."""
    return "".join(c * 4 for c in seq)


def test_game_score():
    assert m.game_score(0, 0) == "0-0"
    assert m.game_score(2, 1) == "30-15"
    assert m.game_score(3, 3) == "Deuce"
    assert m.game_score(5, 5) == "Deuce"
    assert m.game_score(4, 3) == "Adv A"
    assert m.game_score(3, 4) == "Adv B"
    assert m.game_score(4, 2) == "Game A"
    assert m.game_score(6, 8) == "Game B"
    assert m.game_winner(4, 3) is None


def test_play_set_basic():
    r = m.play_set(G("AAAAAA"))
    assert r["games"] == (6, 0) and r["winner"] == "A" and r["used"] == 24
    r = m.play_set(G("ABABABABAB") + G("A"))
    assert r["games"] == (6, 5) and r["winner"] is None


def test_play_set_advantage_goes_on():
    r = m.play_set(G("ABABABABABAB"))
    assert r["games"] == (6, 6) and r["winner"] is None
    r = m.play_set(G("ABABABABABAB") + G("BB") + "AAAA")
    assert r["games"] == (6, 8) and r["winner"] == "B"
    assert r["used"] == 48 + 8


def test_play_set_current_game_and_leftover():
    r = m.play_set(G("AB") + "AAB")
    assert r["games"] == (1, 1) and r["current"] == (2, 1) and r["winner"] is None
    pts = G("AAAAAA") + "BBB"
    r = m.play_set(pts)
    assert r["winner"] == "A" and r["used"] == 24


def test_play_match():
    pts = G("AAAAAA") + G("BBBBBB") + G("BBBBBB")
    r = m.play_match(pts)
    assert r["sets"] == [(6, 0), (0, 6), (0, 6)] and r["winner"] == "B"
    pts = G("AAAAAA") + G("AAAAAA")
    r = m.play_match(pts)
    assert r["sets"] == [(6, 0), (6, 0)] and r["winner"] == "A"
    with pytest.raises(ValueError):
        m.play_match(pts + "A")
    with pytest.raises(ValueError):
        m.play_match("AB", best_of=2)
    with pytest.raises(ValueError):
        m.play_match("AX")


def test_play_match_in_progress():
    r = m.play_match(G("AAAAAA") + G("BB") + "AB")
    assert r["sets"] == [(6, 0)] and r["winner"] is None
    assert r["current_set"] == (0, 2) and r["current"] == (1, 1)
    r = m.play_match("")
    assert r["sets"] == [] and r["current_set"] == (0, 0) and r["current"] == (0, 0)


def test_scoreline():
    assert m.scoreline("") == "0-0"
    assert m.scoreline(G("AAAAAA") + G("BB") + "AABA") == "6-0 0-2 (40-15)"
    assert m.scoreline(G("AAAAAA") + G("BBBBBB") + G("AAAAAA")) == "6-0 0-6 6-0 | A wins"
    assert m.scoreline(G("AAAAAA")) == "6-0 0-0"
