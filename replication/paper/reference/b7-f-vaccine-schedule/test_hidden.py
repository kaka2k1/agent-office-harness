import pytest

import vaxsched as m

HEP = {"name": "HepB", "doses": [{}, {"interval": 28}, {"min_age": 168, "interval": 56}]}
BOOST = {"name": "Boost", "doses": [{}, {"interval": 28}, {"interval": 28}]}
ROTA = {"name": "Rota", "doses": [{"min_age": 42, "max_age": 104}, {"interval": 28, "max_age": 240}]}
LONG = {"name": "Long", "doses": [{"max_age": 30}, {"interval": 28}, {"interval": 28}]}
BIRTH = "2026-01-01"


def test_old_behaviour_without_new_arguments():
    assert m.next_due(HEP, BIRTH, []) == "2026-01-01"
    assert m.next_due(HEP, BIRTH, ["2026-01-01", "2026-03-01"]) == "2026-06-18"
    assert m.status(HEP, BIRTH, ["2026-01-01"], "2026-01-28") == "waiting"
    assert m.invalid_doses(HEP, BIRTH, ["2026-01-01", "2026-01-02"]) == []
    with pytest.raises(ValueError):
        m.next_due(HEP, BIRTH, ["2026-01-01"] * 4)


def test_grace_window_boundaries():
    given = ["2026-01-01", "2026-01-25"]            # 4 days before 2026-01-29
    assert m.invalid_doses(HEP, BIRTH, given, 4) == []
    assert m.next_due(HEP, BIRTH, given, 4) == "2026-06-18"
    given = ["2026-01-01", "2026-01-24"]            # 5 days early
    assert m.invalid_doses(HEP, BIRTH, given, grace_days=4) == ["2026-01-24"]
    assert m.next_due(HEP, BIRTH, given, grace_days=4) == "2026-01-29"
    assert m.next_due(HEP, BIRTH, given) == "2026-06-18"                 # None keeps trusting every dose
    assert m.invalid_doses(HEP, BIRTH, ["2026-01-01", "2026-01-28"], 0) == ["2026-01-28"]
    assert m.invalid_doses(HEP, BIRTH, ["2026-01-01", "2026-01-29"], 0) == []


def test_invalid_dose_does_not_advance_and_interval_is_from_last_valid():
    given = ["2026-01-01", "2026-01-24", "2026-01-29"]
    assert m.invalid_doses(HEP, BIRTH, given, 4) == ["2026-01-24"]
    assert m.next_due(HEP, BIRTH, given, 4) == "2026-06-18"
    assert [e["given"] for e in m.schedule(HEP, BIRTH, given, 4)] == [True, True, False]
    assert m.schedule(HEP, BIRTH, given, 4)[1]["date"] == "2026-01-29"
    # first dose given before its min_age (invalid), the repeat is what counts
    s = {"doses": [{"min_age": 60}, {"interval": 28}]}
    assert m.invalid_doses(s, BIRTH, ["2026-01-10", "2026-03-05"], 2) == ["2026-01-10"]
    assert m.next_due(s, BIRTH, ["2026-01-10", "2026-03-05"], 2) == "2026-04-02"


def test_interval_measured_from_actual_early_date():
    given = ["2026-01-01", "2026-01-25"]
    assert m.next_due(BOOST, BIRTH, given, 4) == "2026-02-22"             # 2026-01-25 + 28, not 02-26
    assert m.next_due(BOOST, BIRTH, given) == "2026-02-22"
    assert m.schedule(BOOST, BIRTH, given, 4)[2] == {"dose": 3, "date": "2026-02-22", "given": False}


def test_extra_doses_in_validation_mode_are_invalid_not_an_error():
    given = ["2026-01-01", "2026-01-29", "2026-07-01", "2026-07-02", "2026-08-01"]
    assert m.invalid_doses(HEP, BIRTH, given, 0) == ["2026-07-02", "2026-08-01"]
    assert m.status(HEP, BIRTH, given, "2027-01-01", grace_days=0) == "complete"
    assert m.next_due(HEP, BIRTH, given, 0) is None
    with pytest.raises(ValueError):
        m.next_due(HEP, BIRTH, given)
    with pytest.raises(ValueError):
        m.invalid_doses(HEP, BIRTH, given)


def test_grace_validation_errors():
    with pytest.raises(ValueError):
        m.next_due(HEP, BIRTH, [], grace_days=-1)
    with pytest.raises(ValueError):
        m.status(HEP, BIRTH, ["2026-02-01", "2026-01-01"], "2026-03-01", 3)
    with pytest.raises(ValueError):
        m.invalid_doses(HEP, BIRTH, ["2026-02-01", "2026-01-01"], 3)


def test_max_age_status_boundaries():
    assert m.next_due(ROTA, BIRTH, []) == "2026-02-12"
    assert m.status(ROTA, BIRTH, [], "2026-02-11") == "waiting"
    assert m.status(ROTA, BIRTH, [], "2026-02-12") == "due"
    assert m.status(ROTA, BIRTH, [], "2026-04-15") == "due"               # 2026-01-01 + 104 days, inclusive
    assert m.status(ROTA, BIRTH, [], "2026-04-16") == "aged_out"
    assert m.next_due(ROTA, BIRTH, []) == "2026-02-12"                    # next_due does not look at today


def test_max_age_when_earliest_date_is_past_the_limit():
    given = ["2026-08-20"]                                                # dose 1 given late (still valid)
    assert m.next_due(ROTA, BIRTH, given) is None                         # dose 2: 2026-09-17 > 2026-08-29
    assert m.status(ROTA, BIRTH, given, "2026-08-25") == "aged_out"       # even though today is before the limit
    assert m.status(ROTA, BIRTH, ["2026-02-12", "2026-03-12"], "2030-01-01") == "complete"
    assert m.status(ROTA, BIRTH, ["2026-02-12"], "2026-08-29") == "due"
    assert m.status(ROTA, BIRTH, ["2026-02-12"], "2026-08-30") == "aged_out"


def test_schedule_with_aged_out_doses():
    assert m.schedule(ROTA, BIRTH, []) == [{"dose": 1, "date": "2026-02-12", "given": False},
                                           {"dose": 2, "date": "2026-03-12", "given": False}]
    assert m.schedule(ROTA, BIRTH, ["2026-08-20"]) == [{"dose": 1, "date": "2026-08-20", "given": True},
                                                       {"dose": 2, "date": None, "given": False}]
    got = m.schedule(LONG, BIRTH, ["2026-03-01"])                         # given after max_age: still valid
    assert got[0] == {"dose": 1, "date": "2026-03-01", "given": True}
    assert [e["date"] for e in got[1:]] == ["2026-03-29", "2026-04-26"]
    tight = {"doses": [{}, {"interval": 28, "max_age": 20}, {"interval": 1}]}
    assert m.schedule(tight, BIRTH, ["2026-01-01"]) == [
        {"dose": 1, "date": "2026-01-01", "given": True},
        {"dose": 2, "date": None, "given": False},
        {"dose": 3, "date": None, "given": False}]


def test_due_list_with_grace_and_max_age():
    pats = [
        {"id": "r-late", "birth": BIRTH, "given": [], "series": ROTA},
        {"id": "r-ok", "birth": "2026-03-01", "given": [], "series": ROTA},
        {"id": "h-early", "birth": BIRTH, "given": ["2026-01-01", "2026-01-20"], "series": HEP},
        {"id": "h-ok", "birth": BIRTH, "given": ["2026-01-01", "2026-01-27"], "series": HEP},
        {"id": "h-done", "birth": BIRTH, "given": ["2026-01-01", "2026-01-29", "2026-07-01"], "series": HEP},
    ]
    today = "2026-04-20"
    # r-late aged out on 04-16; r-ok earliest 04-12 .. latest 06-14 -> due; HepB patients need dose 3 on 06-18 -> waiting
    assert m.due_list(pats, today) == ["r-ok"]
    assert m.due_list(pats, "2026-06-18") == ["h-early", "h-ok"]          # r-ok aged out on 2026-06-14
    assert m.due_list(pats, "2026-01-29") == []                            # nobody is due when every dose is trusted
    assert m.due_list(pats, "2026-01-29", grace_days=4) == ["h-early"]     # its 2026-01-20 dose was too early
    assert m.due_list(pats, "2026-01-29", 4) == ["h-early"]
