import pytest

import catalog as m

CAT = {
    "MATH101": {"credits": 4},
    "MATH201": {"credits": 4, "prereqs": ["MATH101"]},
    "PHYS101": {"credits": 3, "prereqs": ["MATH101"]},
    "CHEM101": {"credits": 3},
    "BIO101": {"credits": 3},
    "ENG101": {"credits": 2},
    "PHYS201": {"credits": 4, "prereqs": ["MATH201", ["PHYS101", "CHEM101"]], "coreqs": ["LAB201"]},
    "LAB201": {"credits": 1, "prereqs": [["PHYS101", "CHEM101"]]},
}


def test_plain_prereqs_still_work():
    plain = {"A": {"credits": 3}, "B": {"credits": 3, "prereqs": ["A"]}, "C": {"credits": 2, "prereqs": ["B", "A"]}}
    assert m.missing_prereqs(plain, set(), "C") == ["A", "B"]
    assert m.eligible_courses(plain, {"A"}) == ["B"]
    assert m.needed_courses(plain, set(), "C") == ["A", "B", "C"]
    assert m.credits_needed(plain, {"A"}, "C") == 5


def test_missing_with_or_group_is_joined_sorted_string():
    assert m.missing_prereqs(CAT, set(), "PHYS201") == ["CHEM101|PHYS101", "LAB201", "MATH201"]
    assert m.missing_prereqs(CAT, set(), "LAB201") == ["CHEM101|PHYS101"]
    assert m.missing_prereqs(CAT, {"CHEM101"}, "PHYS201") == ["LAB201", "MATH201"]
    assert m.missing_prereqs(CAT, {"PHYS101"}, "LAB201") == []
    single = {"X": {"credits": 1, "prereqs": [["B"], "A"]}, "A": {"credits": 1}, "B": {"credits": 1}}
    assert m.missing_prereqs(single, set(), "X") == ["A", "B"]


def test_concurrent_satisfies_coreq_but_not_prereq():
    assert m.missing_prereqs(CAT, set(), "PHYS201", ["LAB201"]) == ["CHEM101|PHYS101", "MATH201"]
    assert m.missing_prereqs(CAT, set(), "PHYS201", concurrent={"MATH201", "PHYS101", "CHEM101"}) == \
        ["CHEM101|PHYS101", "LAB201", "MATH201"]
    done = {"MATH101", "MATH201", "PHYS101"}
    assert m.can_enroll(CAT, done, "PHYS201", ["LAB201"])
    assert not m.can_enroll(CAT, done, "PHYS201")
    assert not m.can_enroll(CAT, {"MATH101", "PHYS101"}, "PHYS201", concurrent=["MATH201", "LAB201"])


def test_can_enroll_basic_rules_still_hold():
    assert m.can_enroll(CAT, {"PHYS101"}, "LAB201")
    assert not m.can_enroll(CAT, {"PHYS101", "LAB201"}, "LAB201")
    assert not m.can_enroll(CAT, set(), "LAB201")
    with pytest.raises(ValueError):
        m.can_enroll(CAT, set(), "NOPE", ["X"])


def test_eligible_excludes_completed_and_concurrent():
    assert m.eligible_courses(CAT, {"MATH101"}) == ["BIO101", "CHEM101", "ENG101", "MATH201", "PHYS101"]
    assert m.eligible_courses(CAT, {"MATH101"}, ["BIO101"]) == ["CHEM101", "ENG101", "MATH201", "PHYS101"]
    got = m.eligible_courses(CAT, {"MATH101", "MATH201", "CHEM101"}, concurrent=["LAB201"])
    assert got == ["BIO101", "ENG101", "PHYS101", "PHYS201"]


def test_needed_picks_cheapest_alternative():
    assert m.needed_courses(CAT, set(), "PHYS201") == ["CHEM101", "LAB201", "MATH101", "MATH201", "PHYS201"]
    assert m.credits_needed(CAT, set(), "PHYS201") == 16
    assert m.needed_courses(CAT, {"MATH101", "PHYS101"}, "PHYS201") == ["LAB201", "MATH201", "PHYS201"]
    assert m.credits_needed(CAT, {"MATH101", "PHYS101"}, "PHYS201") == 9


def test_needed_alternative_tie_goes_to_smallest_code():
    # with MATH101 done PHYS101 and CHEM101 both cost 3 -> CHEM101 wins the tie
    assert m.needed_courses(CAT, {"MATH101"}, "LAB201") == ["CHEM101", "LAB201"]
    assert m.credits_needed(CAT, {"MATH101"}, "PHYS201") == 12


def test_needed_alternative_uses_standalone_cost_not_shared_cost():
    cat = {
        "M1": {"credits": 4},
        "M2": {"credits": 4, "prereqs": ["M1"]},
        "P1": {"credits": 3, "prereqs": ["M1"]},
        "C1": {"credits": 4},
        "T": {"credits": 5, "prereqs": ["M2", ["P1", "C1"]]},
    }
    # standalone: P1 costs 3 + 4 = 7, C1 costs 4 -> C1, even though M1 is needed anyway (P1 would add only 3)
    assert m.needed_courses(cat, set(), "T") == ["C1", "M1", "M2", "T"]
    assert m.credits_needed(cat, set(), "T") == 17


def test_mutual_coreqs_do_not_loop():
    cat = {"A": {"credits": 2, "coreqs": ["B"]}, "B": {"credits": 3, "coreqs": ["A"]}, "C": {"credits": 1, "prereqs": ["A"]}}
    assert m.needed_courses(cat, set(), "A") == ["A", "B"]
    assert m.credits_needed(cat, set(), "C") == 6
    assert m.needed_courses(cat, {"B"}, "A") == ["A"]
    assert m.can_enroll(cat, set(), "A", ["B"]) and not m.can_enroll(cat, set(), "A")


def test_unknown_course_in_closure_is_error():
    cat = {"A": {"credits": 2, "prereqs": ["GHOST"]}}
    with pytest.raises(ValueError):
        m.needed_courses(cat, set(), "A")
