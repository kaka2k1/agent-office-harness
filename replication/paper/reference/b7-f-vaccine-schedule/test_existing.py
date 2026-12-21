import pytest

import vaxsched as m

HEP = {"name": "HepB", "doses": [{}, {"interval": 28}, {"min_age": 168, "interval": 56}]}
BIRTH = "2026-01-01"


def test_next_due():
    assert m.next_due(HEP, BIRTH, []) == "2026-01-01"
    assert m.next_due(HEP, BIRTH, ["2026-01-01"]) == "2026-01-29"
    assert m.next_due(HEP, BIRTH, ["2026-01-01", "2026-03-01"]) == "2026-06-18"     # min age wins
    assert m.next_due(HEP, BIRTH, ["2026-01-01", "2026-03-01", "2026-07-01"]) is None


def test_status():
    assert m.status(HEP, BIRTH, ["2026-01-01"], "2026-01-28") == "waiting"
    assert m.status(HEP, BIRTH, ["2026-01-01"], "2026-01-29") == "due"
    assert m.status(HEP, BIRTH, ["2026-01-01", "2026-01-29", "2026-07-01"], "2027-01-01") == "complete"


def test_schedule_projects_missing_doses():
    assert m.schedule(HEP, BIRTH, ["2026-02-10"]) == [
        {"dose": 1, "date": "2026-02-10", "given": True},
        {"dose": 2, "date": "2026-03-10", "given": False},
        {"dose": 3, "date": "2026-06-18", "given": False},
    ]


def test_validation_and_due_list():
    with pytest.raises(ValueError):
        m.next_due(HEP, BIRTH, ["2026-01-01"] * 4)
    with pytest.raises(ValueError):
        m.status(HEP, BIRTH, ["2026-02-01", "2026-01-01"], "2026-03-01")
    pats = [{"id": "p2", "birth": BIRTH, "given": [], "series": HEP},
            {"id": "p1", "birth": BIRTH, "given": ["2026-01-01"], "series": HEP},
            {"id": "p3", "birth": "2026-03-01", "given": [], "series": HEP}]
    assert m.due_list(pats, "2026-02-01") == ["p1", "p2"]
