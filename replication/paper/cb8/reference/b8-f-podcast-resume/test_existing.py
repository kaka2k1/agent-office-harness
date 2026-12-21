import podcast as m

EPS = [("a", 1000), ("b", 2000), ("c", 600)]


def test_remaining_and_finished():
    assert m.remaining(100, 30) == 70
    assert m.remaining(100, 130) == 0
    assert m.is_finished(100, 70) is True       # exactly 30 left
    assert m.is_finished(100, 69) is False
    assert m.is_finished(100, 95, tail=5) is True
    assert m.is_finished(100, 94, tail=5) is False


def test_resume_point():
    assert m.resume_point(1000, 400) == 400
    assert m.resume_point(1000, 980) == 0
    assert m.resume_point(1000, 0) == 0


def test_unfinished_and_plan():
    pos = {"a": 100, "b": 1990}
    assert m.unfinished(EPS, pos) == ["a", "c"]
    assert m.resume_plan(EPS, pos) == [("a", 100), ("c", 0)]


def test_queue_remaining():
    pos = {"a": 100, "b": 1990}
    assert m.queue_remaining(EPS, pos) == 900 + 600
    assert m.queue_remaining([], {}) == 0


def test_fit_in_budget_skips_and_continues():
    pos = {"a": 100, "b": 1990}
    assert m.fit_in_budget(EPS, pos, 1500) == ["a", "c"]
    assert m.fit_in_budget(EPS, pos, 899) == ["c"]
    assert m.fit_in_budget(EPS, pos, 100) == []
