import pytest

import karaoke as m

PERFECT = (60, 60, 0)


def test_defaults_unchanged():
    assert m.note_score(60.75, 60) == (60, "good")
    assert m.note_score(60.75, 60, 0, "normal") == (60, "good")
    notes = [(60, 60, 0), (62.5, 60, 0), (70, 60, 0)]
    assert m.session_score(notes) == {"points": 130, "max_points": 300, "percent": 43, "misses": 1}
    assert m.session_score(notes, "normal", False) == m.session_score(notes)
    assert m.report(notes)[-1] == "Total 130/300 (43%) grade C"


def test_difficulty_scales_pitch_tolerance():
    # diff 0.75 semitones
    assert m.note_score(60.75, 60, 0, "easy") == (100, "perfect")
    assert m.note_score(60.75, 60, 0, "normal") == (60, "good")
    assert m.note_score(60.75, 60, 0, "hard") == (60, "good")
    # diff 0.25 / 0.5
    assert m.note_score(60.25, 60, 0, "hard") == (100, "perfect")
    assert m.note_score(60.5, 60, difficulty="hard") == (60, "good")
    # diff 1.5: good (normal), good (easy), ok (hard)
    assert m.note_score(61.5, 60, difficulty="normal") == (60, "good")
    assert m.note_score(61.5, 60, difficulty="easy") == (60, "good")
    assert m.note_score(61.5, 60, difficulty="hard") == (30, "ok")
    assert m.note_score(61.75, 60, difficulty="hard") == (0, "miss")


def test_difficulty_boundaries_inclusive_for_easy():
    # easy thresholds: 0.75 / 2.25 / 4.5
    assert m.note_score(62.25, 60, difficulty="easy") == (60, "good")
    assert m.note_score(62.5, 60, difficulty="easy") == (30, "ok")
    assert m.note_score(64.5, 60, difficulty="easy") == (30, "ok")
    assert m.note_score(64.75, 60, difficulty="easy") == (0, "miss")
    assert m.note_score(64.5, 60, 0, "normal") == (0, "miss")


def test_timing_windows_do_not_depend_on_difficulty():
    for d in ("easy", "normal", "hard"):
        assert m.note_score(60, 60, 100, d) == (100, "perfect")
        assert m.note_score(60, 60, 101, d) == (50, "perfect")
        assert m.note_score(60, 60, -300, d) == (50, "perfect")
        assert m.note_score(60, 60, 301, d) == (0, "miss")
        assert m.note_score(None, 60, 0, d) == (0, "miss")
    assert m.note_score(60.5, 60, 150, "easy") == (50, "perfect")


def test_session_score_with_difficulty():
    notes = [(60.75, 60, 0)]
    assert m.session_score(notes)["percent"] == 60
    assert m.session_score(notes, "easy") == {"points": 100, "max_points": 100, "percent": 100, "misses": 0}
    assert m.session_score(notes, difficulty="hard")["points"] == 60
    far = [(65, 60, 0)]
    assert m.session_score(far, "easy")["misses"] == 1
    assert m.session_score(far, "normal")["misses"] == 1


def test_combo_multiplier_steps_every_four_notes_up_to_x4():
    nine = [PERFECT] * 9
    # streak 1-4: x1, 5-8: x2, 9: x3
    assert m.session_score(nine, combo=True)["points"] == 4 * 100 + 4 * 200 + 300
    twenty = [PERFECT] * 20
    r = m.session_score(twenty, "normal", True)
    assert r["points"] == 5600 and r["max_points"] == 5600 and r["percent"] == 100
    assert m.session_score(twenty)["points"] == 2000


def test_max_points_include_the_combo_so_percent_never_exceeds_100():
    r = m.session_score([PERFECT] * 9, combo=True)
    assert r["max_points"] == 1500
    assert r["percent"] == 100
    assert m.session_score([PERFECT] * 5, combo=True)["max_points"] == 600
    assert m.session_score([], combo=True) == {"points": 0, "max_points": 0, "percent": 0, "misses": 0}
    assert m.session_score([PERFECT] * 9)["max_points"] == 900


def test_miss_resets_the_streak():
    notes = [PERFECT] * 5 + [(70, 60, 0)] + [PERFECT] * 5
    r = m.session_score(notes, combo=True)
    assert r["points"] == (400 + 200) + 0 + (400 + 200)
    assert r["max_points"] == 2100
    assert r["percent"] == 57
    assert r["misses"] == 1
    # a note that is a miss only because of its timing also breaks the streak
    late = [PERFECT] * 4 + [(60, 60, 400)] + [PERFECT] * 2
    assert m.session_score(late, combo=True)["points"] == 400 + 0 + 200


def test_ok_and_half_point_notes_keep_the_streak_and_are_multiplied():
    notes = [PERFECT] * 4 + [(62.5, 60, 0)] + [PERFECT]
    r = m.session_score(notes, combo=True)
    assert r == {"points": 660, "max_points": 800, "percent": 82, "misses": 0}
    half = [PERFECT] * 4 + [(60, 60, 200)]
    assert m.session_score(half, combo=True)["points"] == 400 + 50 * 2


def test_report_with_combo_and_difficulty():
    notes = [PERFECT] * 4 + [(62.5, 60, 0)] + [PERFECT]
    assert m.report(notes, combo=True) == [
        "01 perfect 100", "02 perfect 100", "03 perfect 100", "04 perfect 100",
        "05 ok 60 (x2)", "06 perfect 200 (x2)", "Total 660/800 (82%) grade A"]
    assert m.report(notes)[4:] == ["05 ok 30", "06 perfect 100", "Total 530/600 (88%) grade A"]
    assert m.report([(60.75, 60, 0)], "easy") == ["01 perfect 100", "Total 100/100 (100%) grade S"]
    assert m.report([(60.75, 60, 0)] * 5, "easy", True)[4] == "05 perfect 200 (x2)"


def test_combo_with_difficulty_together():
    notes = [(60.75, 60, 0)] * 5      # perfect on easy, good on normal
    assert m.session_score(notes, "easy", True)["points"] == 4 * 100 + 200
    assert m.session_score(notes, "normal", True)["points"] == 4 * 60 + 120
    assert m.session_score(notes, "normal", True)["percent"] == (4 * 60 + 120) * 100 // 600


def test_unknown_difficulty():
    for call in (
        lambda: m.note_score(60, 60, 0, "extreme"),
        lambda: m.session_score([], "Easy"),
        lambda: m.session_score([PERFECT], difficulty="x", combo=True),
        lambda: m.report([], "insane"),
    ):
        with pytest.raises(ValueError):
            call()
