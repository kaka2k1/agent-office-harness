import pytest

import workout as m

PLAN = [
    {"name": "Squat", "sets": 3, "reps": 5, "weight": 100.0},
    {"name": "Pull-up", "sets": 3, "reps": 8, "weight": 0},
    {"name": "Bench", "sets": 4, "reps": 6, "weight": 60, "step": 5},
]


def test_volumes():
    assert m.exercise_volume(PLAN[0]) == 1500
    assert m.exercise_volume(PLAN[1]) == 0
    assert m.session_volume(PLAN) == 1500 + 0 + 1440
    assert m.program_volume(PLAN, 4, 2) == 4 * 2 * 2940
    assert m.program_volume(PLAN, 0) == 0
    assert m.session_volume([]) == 0


def test_validation():
    with pytest.raises(ValueError):
        m.exercise_volume({"name": "x", "sets": 0, "reps": 5, "weight": 10})
    with pytest.raises(ValueError):
        m.exercise_volume({"name": "x", "sets": 3, "reps": 5, "weight": -1})
    with pytest.raises(ValueError):
        m.program_volume(PLAN, -1)


def test_format():
    assert m.format_session(PLAN) == ["Squat 3x5 @ 100.0kg", "Pull-up 3x8 @ bodyweight", "Bench 4x6 @ 60.0kg"]


def test_heaviest():
    assert m.heaviest(PLAN) == "Squat"
    assert m.heaviest([]) is None
    assert m.heaviest([{"name": "a", "weight": 5}, {"name": "b", "weight": 5}]) == "a"
