import pytest

import tennis as m


def G(seq):
    """Each character = a game won to love by that player."""
    return "".join(c * 4 for c in seq)


SIX_ALL = G("ABABABABABAB")        # 6-6 in games, 48 points


def test_default_is_still_advantage_set():
    r = m.play_set(SIX_ALL)
    assert r["games"] == (6, 6) and r["winner"] is None and r["used"] == 48
    assert r["in_tiebreak"] is False and r["tiebreak"] is None
    r = m.play_set(SIX_ALL + G("AA"))
    assert r["games"] == (8, 6) and r["winner"] == "A"
    assert m.scoreline(G("AAAAAA")) == "6-0 0-0"


def test_tiebreak_decides_set_at_six_all():
    r = m.play_set(SIX_ALL + "AAAAAAA", tiebreak_to=7)
    assert r["games"] == (7, 6) and r["winner"] == "A"
    assert r["tiebreak"] == (7, 0) and r["in_tiebreak"] is False
    assert r["used"] == 48 + 7 and r["current"] == (0, 0)
    r = m.play_set(SIX_ALL + "BABBABBBB", 7)
    assert r["games"] == (6, 7) and r["winner"] == "B"
    assert r["tiebreak"] == (2, 7) and r["used"] == 48 + 9


def test_tiebreak_needs_lead_of_two():
    tb = "AAAAAABBBBBB" + "A"            # 7-6: not over yet
    r = m.play_set(SIX_ALL + tb, tiebreak_to=7)
    assert r["winner"] is None and r["games"] == (6, 6)
    assert r["in_tiebreak"] is True and r["current"] == (7, 6) and r["tiebreak"] is None
    r = m.play_set(SIX_ALL + tb + "BBB", tiebreak_to=7)
    assert r["winner"] == "B" and r["games"] == (6, 7) and r["tiebreak"] == (7, 9)
    assert r["used"] == 48 + 13 + 3
    r = m.play_set(SIX_ALL + "AAAAAAAB", tiebreak_to=7)
    assert r["winner"] == "A" and r["used"] == 48 + 7     # decided at 7-0; the 'B' is not consumed


def test_tiebreak_in_progress_state():
    r = m.play_set(SIX_ALL + "AAB", tiebreak_to=7)
    assert r["winner"] is None and r["games"] == (6, 6)
    assert r["in_tiebreak"] is True and r["current"] == (2, 1) and r["used"] == 51
    r = m.play_set(SIX_ALL, tiebreak_to=7)
    assert r["in_tiebreak"] is True and r["current"] == (0, 0) and r["winner"] is None


def test_tiebreak_only_at_exactly_six_all():
    five_all = G("ABABABABAB")
    r = m.play_set(five_all + G("A"), tiebreak_to=7)      # 6-5
    assert r["games"] == (6, 5) and r["winner"] is None and r["in_tiebreak"] is False
    r = m.play_set(five_all + G("AA"), tiebreak_to=7)     # 7-5: won by two games, no tiebreak
    assert r["games"] == (7, 5) and r["winner"] == "A" and r["tiebreak"] is None
    r = m.play_set(five_all + G("A") + G("B"), tiebreak_to=7)   # 6-6
    assert r["in_tiebreak"] is True and r["games"] == (6, 6) and r["current"] == (0, 0)
    r = m.play_set(five_all + G("B") + G("A"), tiebreak_to=7)   # 5-6 then 6-6
    assert r["in_tiebreak"] is True and r["games"] == (6, 6)
    r = m.play_set(G("AAAAAA") + "A", tiebreak_to=7)
    assert r["winner"] == "A" and r["games"] == (6, 0) and r["used"] == 24


def test_custom_tiebreak_length():
    r = m.play_set(SIX_ALL + "A" * 9, tiebreak_to=10)
    assert r["winner"] is None and r["current"] == (9, 0)
    r = m.play_set(SIX_ALL + "A" * 10, tiebreak_to=10)
    assert r["winner"] == "A" and r["tiebreak"] == (10, 0)
    r = m.play_set(SIX_ALL + "B" * 5 + "A" * 9 + "B" * 4 + "A" * 2, tiebreak_to=10)
    # 0-5, 9-5, 9-9, then 10-9 (not over), 11-9 -> A wins
    assert r["tiebreak"] == (11, 9) and r["winner"] == "A"


def test_match_final_set_tiebreak_flag():
    pts = G("AAAAAA") + G("BBBBBB") + SIX_ALL           # 1-1 in sets, third set at 6-6
    r = m.play_match(pts, tiebreak_to=7)
    assert r["sets"] == [(6, 0), (0, 6)] and r["winner"] is None
    assert r["current_set"] == (6, 6) and r["in_tiebreak"] is True
    r = m.play_match(pts, tiebreak_to=7, final_set_tiebreak=False)
    assert r["in_tiebreak"] is False and r["current_set"] == (6, 6) and r["current"] == (0, 0)
    r = m.play_match(pts + G("AA"), 3, 7, False)
    assert r["winner"] == "A" and r["sets"][-1] == (8, 6) and r["tiebreaks"][-1] is None


def test_non_deciding_set_keeps_tiebreak_when_final_flag_is_false():
    pts = SIX_ALL + "A" * 7 + G("BB")
    r = m.play_match(pts, tiebreak_to=7, final_set_tiebreak=False)
    assert r["sets"] == [(7, 6)] and r["tiebreaks"] == [(7, 0)]
    assert r["current_set"] == (0, 2) and r["winner"] is None


def test_best_of_five_deciding_set():
    a6, b6 = G("AAAAAA"), G("BBBBBB")
    pts = a6 + b6 + a6 + b6                          # 2-2 in sets
    r = m.play_match(pts + SIX_ALL, best_of=5, tiebreak_to=7, final_set_tiebreak=False)
    assert r["in_tiebreak"] is False and r["current_set"] == (6, 6)
    r = m.play_match(pts + SIX_ALL, best_of=5, tiebreak_to=7)
    assert r["in_tiebreak"] is True and r["winner"] is None
    # 2-1 up for A in a best of 5: the third set is NOT the deciding set
    r = m.play_match(a6 + b6 + a6 + SIX_ALL, best_of=5, tiebreak_to=7, final_set_tiebreak=False)
    assert r["sets"] == [(6, 0), (0, 6), (6, 0)] and r["in_tiebreak"] is True
    # best_of=1: the only set is the deciding set
    r = m.play_match(SIX_ALL, best_of=1, tiebreak_to=7, final_set_tiebreak=False)
    assert r["in_tiebreak"] is False


def test_tiebreak_sets_listed_in_match_result():
    pts2 = G("AAAAAA") + SIX_ALL + "B" * 7
    r = m.play_match(pts2, tiebreak_to=7)
    assert r["sets"] == [(6, 0), (6, 7)] and r["tiebreaks"] == [None, (0, 7)]
    assert r["winner"] is None and r["current_set"] == (0, 0) and r["current"] == (0, 0)
    r = m.play_match(pts2 + G("AA"), tiebreak_to=7)
    assert r["winner"] is None and r["current_set"] == (2, 0)
    pts = SIX_ALL + "A" * 7 + G("AAAAAA")
    r = m.play_match(pts, tiebreak_to=7)
    assert r["winner"] == "A" and r["sets"] == [(7, 6), (6, 0)]
    assert r["tiebreaks"] == [(7, 0), None] and r["in_tiebreak"] is False
    with pytest.raises(ValueError):
        m.play_match(pts + "A", tiebreak_to=7)


def test_scoreline_with_tiebreaks():
    done = SIX_ALL + "A" * 5 + "B" * 5 + "AA" + G("AAAAAA")
    # first set 7-6 after a 7-5 tie-break; the loser scored 5 -> "7-6(5)"
    assert m.scoreline(done, tiebreak_to=7) == "7-6(5) 6-0 | A wins"
    assert m.scoreline(SIX_ALL + "BBBBBBB", tiebreak_to=7) == "6-7(0) 0-0"
    pts = G("AAAAAA") + G("BBB") + "A" + "BB"
    assert m.scoreline(pts, tiebreak_to=7) == "6-0 0-3 (15-30)"
    in_tb = G("AAAAAA") + SIX_ALL + "AAB"
    assert m.scoreline(in_tb, tiebreak_to=7) == "6-0 6-6 (TB 2-1)"
    assert m.scoreline(in_tb) == "6-0 6-6 (30-15)"
    assert m.scoreline(G("AAAAAA") + SIX_ALL, tiebreak_to=7) == "6-0 6-6 (TB 0-0)"
    assert m.scoreline("", tiebreak_to=7) == "0-0"


def test_validation_of_new_parameters():
    with pytest.raises(ValueError):
        m.play_set("AB", tiebreak_to=0)
    with pytest.raises(ValueError):
        m.play_match("AB", tiebreak_to=0)
    with pytest.raises(ValueError):
        m.scoreline("AB", tiebreak_to=-3)
    with pytest.raises(ValueError):
        m.play_set("AXB", tiebreak_to=7)
