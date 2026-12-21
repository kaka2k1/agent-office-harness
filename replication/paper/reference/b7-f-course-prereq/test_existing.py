import pytest

import catalog as m

CAT = {
    "MATH101": {"credits": 4},
    "MATH201": {"credits": 4, "prereqs": ["MATH101"]},
    "PHYS101": {"credits": 3, "prereqs": ["MATH101"]},
    "PHYS201": {"credits": 4, "prereqs": ["MATH201", "PHYS101"]},
    "ENG101": {"credits": 2},
}


def test_missing_and_can_enroll():
    assert m.missing_prereqs(CAT, set(), "PHYS201") == ["MATH201", "PHYS101"]
    assert m.missing_prereqs(CAT, {"MATH201"}, "PHYS201") == ["PHYS101"]
    assert m.can_enroll(CAT, {"MATH201", "PHYS101"}, "PHYS201")
    assert not m.can_enroll(CAT, {"MATH101"}, "PHYS201")
    assert not m.can_enroll(CAT, {"MATH101"}, "MATH101")
    with pytest.raises(ValueError):
        m.can_enroll(CAT, set(), "NOPE")


def test_eligible():
    assert m.eligible_courses(CAT, set()) == ["ENG101", "MATH101"]
    assert m.eligible_courses(CAT, {"MATH101"}) == ["ENG101", "MATH201", "PHYS101"]


def test_needed_and_credits():
    assert m.needed_courses(CAT, set(), "PHYS201") == ["MATH101", "MATH201", "PHYS101", "PHYS201"]
    assert m.needed_courses(CAT, {"MATH101"}, "PHYS201") == ["MATH201", "PHYS101", "PHYS201"]
    assert m.needed_courses(CAT, {"PHYS201"}, "PHYS201") == []
    assert m.credits_needed(CAT, set(), "PHYS201") == 15
    assert m.credits_needed(CAT, {"MATH101", "PHYS101"}, "PHYS201") == 8
