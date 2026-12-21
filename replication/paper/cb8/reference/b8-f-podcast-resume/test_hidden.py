import pytest

import podcast as m

EPS = [("a", 1000), ("b", 2000), ("c", 600)]
POS = {"a": 100, "b": 1990}


def test_default_behaviour_unchanged():
    assert m.remaining(100, 30) == 70
    assert m.resume_point(1000, 400) == 400
    assert m.resume_plan(EPS, POS) == [("a", 100), ("c", 0)]
    assert m.queue_remaining(EPS, POS) == 1500
    assert m.fit_in_budget(EPS, POS, 899) == ["c"]


def test_remaining_scales_with_speed():
    assert m.remaining(3600, 600, 2.0) == 1500.0
    assert m.remaining(3600, 600, 0.5) == 6000.0
    assert m.remaining(3600, 600, speed=1.25) == 2400.0
    assert m.remaining(100, 150, 2.0) == 0
    with pytest.raises(ValueError):
        m.remaining(100, 0, 0)
    with pytest.raises(ValueError):
        m.remaining(100, 0, -1.5)


def test_resume_point_rewinds_but_not_below_zero():
    assert m.resume_point(3600, 600, 30, 15) == 585
    assert m.resume_point(3600, 600, rewind=15) == 585
    assert m.resume_point(3600, 10, rewind=15) == 0
    assert m.resume_point(3600, 15, rewind=15) == 0
    assert m.resume_point(3600, 16, rewind=15) == 1
    assert m.resume_point(3600, 0, rewind=15) == 0
    assert m.resume_point(3600, 600, rewind=0) == 600


def test_finished_episode_restarts_at_zero_without_rewind():
    # 20 seconds left <= tail 30: finished, restarts at 0 (not at pos - rewind)
    assert m.resume_point(3600, 3580, 30, 15) == 0
    # exactly `tail` left is finished; one more second left is not
    assert m.resume_point(3600, 3570, 30, 15) == 0
    assert m.resume_point(3600, 3569, 30, 15) == 3554


def test_resume_plan_with_rewind():
    assert m.resume_plan(EPS, POS, 30, 30) == [("a", 70), ("c", 0)]
    assert m.resume_plan(EPS, {"a": 100, "b": 1990, "c": 500}, rewind=60) == [("a", 40), ("c", 440)]
    assert m.resume_plan(EPS, POS, rewind=500) == [("a", 0), ("c", 0)]


def test_queue_remaining_with_speed():
    assert m.queue_remaining(EPS, POS, 30, 2.0) == 750.0
    assert m.queue_remaining(EPS, POS, speed=0.5) == 3000.0
    assert m.queue_remaining([], {}, speed=2.0) == 0


def test_queue_remaining_counts_from_rewound_position():
    # a: from 70 -> 930 left; c: from 0 -> 600; b is finished (10 left) and stays excluded
    assert m.queue_remaining(EPS, POS, rewind=30) == 1530
    assert m.queue_remaining(EPS, POS, 30, 2.0, 30) == 765.0
    # a: 100 -> 0 (1000 left); b untouched (2000); c: 300 -> 200 (400 left)
    assert m.queue_remaining(EPS, {"a": 100, "c": 300}, speed=2.0, rewind=100) == 1700.0


def test_tail_is_measured_in_audio_seconds_not_wall_time():
    eps = [("x", 1000)]
    # 20 s of audio left: finished, even though at 0.5x it would take 40 s of wall time
    assert m.queue_remaining(eps, {"x": 980}, 30, 0.5) == 0
    assert m.fit_in_budget(eps, {"x": 980}, 1000, 30, 0.5) == []
    # 40 s of audio left: not finished, even though at 2x it takes only 20 s of wall time
    assert m.queue_remaining(eps, {"x": 960}, 30, 2.0) == 20.0
    assert m.fit_in_budget(eps, {"x": 960}, 20, 30, 2.0) == ["x"]


def test_fit_in_budget_uses_wall_time_and_inclusive_budget():
    # speed 2: a needs 450, c needs 300 wall seconds
    assert m.fit_in_budget(EPS, POS, 750, speed=2.0) == ["a", "c"]
    assert m.fit_in_budget(EPS, POS, 749, speed=2.0) == ["a"]
    assert m.fit_in_budget(EPS, POS, 450, 30, 2.0) == ["a"]
    assert m.fit_in_budget(EPS, POS, 449, 30, 2.0) == ["c"]
    assert m.fit_in_budget(EPS, POS, 299, 30, 2.0) == []


def test_fit_in_budget_with_rewind():
    # rewind 100: a restarts from 0 and needs 1000, c needs 600
    assert m.fit_in_budget(EPS, POS, 1600, rewind=100) == ["a", "c"]
    assert m.fit_in_budget(EPS, POS, 1599, rewind=100) == ["a"]
    assert m.fit_in_budget(EPS, POS, 999, rewind=100) == ["c"]


def test_invalid_speed_and_rewind():
    for bad in (0, -1):
        with pytest.raises(ValueError):
            m.queue_remaining([], {}, speed=bad)
        with pytest.raises(ValueError):
            m.fit_in_budget([], {}, 100, speed=bad)
    with pytest.raises(ValueError):
        m.resume_point(100, 10, rewind=-1)
    with pytest.raises(ValueError):
        m.resume_plan([], {}, rewind=-1)
    with pytest.raises(ValueError):
        m.queue_remaining([], {}, rewind=-5)
    with pytest.raises(ValueError):
        m.fit_in_budget([], {}, 10, rewind=-5)
