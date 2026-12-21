import karaoke as m


def test_note_score_pitch_bands():
    assert m.note_score(60, 60) == (100, "perfect")
    assert m.note_score(60.5, 60) == (100, "perfect")
    assert m.note_score(60.75, 60) == (60, "good")
    assert m.note_score(58.5, 60) == (60, "good")
    assert m.note_score(63, 60) == (30, "ok")
    assert m.note_score(63.25, 60) == (0, "miss")
    assert m.note_score(None, 60) == (0, "miss")


def test_note_score_timing():
    assert m.note_score(60, 60, 100) == (100, "perfect")
    assert m.note_score(60, 60, -101) == (50, "perfect")
    assert m.note_score(61, 60, 250) == (30, "good")
    assert m.note_score(63, 60, 300) == (15, "ok")
    assert m.note_score(60, 60, 301) == (0, "miss")


def test_session_score():
    notes = [(60, 60, 0), (61, 60, 0), (62.5, 60, 50), (70, 60, 0), (60, 60, 400)]
    r = m.session_score(notes)
    assert r == {"points": 190, "max_points": 500, "percent": 38, "misses": 2}
    assert m.session_score([]) == {"points": 0, "max_points": 0, "percent": 0, "misses": 0}


def test_grade():
    assert [m.grade(p) for p in (100, 90, 89, 75, 74, 50, 49, 0)] == ["S", "S", "A", "A", "B", "B", "C", "C"]


def test_report():
    notes = [(60, 60, 0), (62.5, 60, 0), (70, 60, 0)]
    assert m.report(notes) == ["01 perfect 100", "02 ok 30", "03 miss 0", "Total 130/300 (43%) grade C"]
