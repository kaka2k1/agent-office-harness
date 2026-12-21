import pytest

import workout as m

PLAN = [
    {"name": "Squat", "sets": 3, "reps": 5, "weight": 100.0},
    {"name": "Pull-up", "sets": 3, "reps": 8, "weight": 0},
    {"name": "Bench", "sets": 4, "reps": 6, "weight": 60, "step": 5},
]
SQUAT = PLAN[0]


def test_default_behaviour_unchanged():
    assert m.exercise_weight(SQUAT) == 100.0
    assert m.exercise_volume(SQUAT) == 1500
    assert m.session_volume(PLAN) == 2940
    assert m.program_volume(PLAN, 4, 2) == 23520
    assert m.format_session(PLAN)[0] == "Squat 3x5 @ 100.0kg"


def test_weekly_progression_without_deload():
    assert [m.exercise_weight(SQUAT, w) for w in range(1, 6)] == [100.0, 102.5, 105.0, 107.5, 110.0]
    assert [m.exercise_weight(PLAN[2], w) for w in (1, 2, 3)] == [60, 65, 70]
    assert m.exercise_weight(SQUAT, week=3, deload_every=None) == 105.0


def test_deload_weeks_do_not_count_towards_progression():
    ws = [m.exercise_weight(SQUAT, w, 4) for w in range(1, 10)]
    # w4: 50% of week 3 (105) = 52.5 ; w5 continues as if w4 had not happened
    assert ws[:5] == [100.0, 102.5, 105.0, 52.5, 107.5]
    assert ws[5:7] == [110.0, 112.5]
    assert ws[8] == 115.0


def test_deload_rounds_half_up_to_2_5():
    # week 8 deload: 50% of 112.5 = 56.25 -> exactly between 55 and 57.5 -> 57.5
    assert m.exercise_weight(SQUAT, 8, 4) == 57.5
    # 50% of 92.5 = 46.25 -> 47.5 (not 45.0)
    assert m.exercise_weight({"name": "x", "sets": 1, "reps": 1, "weight": 90.0}, 3, 3) == 47.5
    # 50% of 102.5 = 51.25 -> 52.5
    assert m.exercise_weight(SQUAT, 3, 3) == 52.5
    # base not a multiple of 2.5: week 3 weighs 66, 50% = 33.0 -> nearest multiple of 2.5 is 32.5
    odd = {"name": "y", "sets": 1, "reps": 1, "weight": 61, "step": 2.5}
    assert m.exercise_weight(odd, 2, 4) == 63.5
    assert m.exercise_weight(odd, 4, 4) == 32.5


def test_deload_every_two():
    ex = {"name": "z", "sets": 1, "reps": 1, "weight": 100, "step": 5}
    assert [m.exercise_weight(ex, w, 2) for w in range(1, 6)] == [100, 50.0, 105, 52.5, 110]


def test_bodyweight_exercise_never_changes():
    pu = PLAN[1]
    assert [m.exercise_weight(pu, w, 3) for w in range(1, 7)] == [0, 0, 0, 0, 0, 0]
    assert m.exercise_volume(pu, 6, 3) == 0
    assert m.format_exercise(pu, 3, 3) == "Pull-up 3x8 @ bodyweight (deload)"
    assert m.format_exercise(pu, 2, 3) == "Pull-up 3x8 @ bodyweight"


def test_volume_functions_with_week_and_deload():
    assert m.exercise_volume(SQUAT, 3) == 1575
    assert m.exercise_volume(SQUAT, 4, 4) == 787.5
    assert m.session_volume(PLAN, 3) == 3255
    assert m.session_volume(PLAN, 4, 4) == 787.5 + 840
    assert m.session_volume(PLAN, week=4, deload_every=4) == 1627.5
    assert m.session_volume([], 4, 4) == 0


def test_program_volume_with_progression_and_deload():
    assert m.program_volume(PLAN, 4, progressive=True) == 2940 + 3097.5 + 3255 + 3412.5
    assert m.program_volume(PLAN, 4, progressive=True, deload_every=4) == 10920.0
    assert m.program_volume(PLAN, 4, 2, True, 4) == 21840.0
    assert m.program_volume(PLAN, 0, 3, True, 4) == 0
    # flat program: deload_every has no effect unless progressive=True
    assert m.program_volume(PLAN, 4, deload_every=4) == 4 * 2940
    assert m.program_volume(PLAN, 3, 2, False, 4) == 6 * 2940


def test_format_session_marks_deload_weeks():
    assert m.format_session(PLAN, 3, 4) == ["Squat 3x5 @ 105.0kg", "Pull-up 3x8 @ bodyweight", "Bench 4x6 @ 70.0kg"]
    assert m.format_session(PLAN, 4, 4) == [
        "Squat 3x5 @ 52.5kg (deload)", "Pull-up 3x8 @ bodyweight (deload)", "Bench 4x6 @ 35.0kg (deload)"]
    assert m.format_session(PLAN, week=2) == ["Squat 3x5 @ 102.5kg", "Pull-up 3x8 @ bodyweight", "Bench 4x6 @ 65.0kg"]


def test_invalid_week_and_deload_every():
    with pytest.raises(ValueError):
        m.exercise_weight(SQUAT, 0)
    with pytest.raises(ValueError):
        m.session_volume(PLAN, week=-2)
    for bad in (0, 1, -3):
        with pytest.raises(ValueError):
            m.exercise_weight(SQUAT, 2, bad)
        with pytest.raises(ValueError):
            m.format_session(PLAN, 2, bad)
        with pytest.raises(ValueError):
            m.program_volume(PLAN, 3, deload_every=bad)
        with pytest.raises(ValueError):
            m.program_volume(PLAN, 3, 1, True, bad)
    with pytest.raises(ValueError):
        m.program_volume(PLAN, -1, progressive=True, deload_every=4)
