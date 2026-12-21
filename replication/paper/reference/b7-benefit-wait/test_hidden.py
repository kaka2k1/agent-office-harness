import datetime

import pytest

from benefits import PLANS, eligibility_date, eligible_plans, enrollment_deadline, is_eligible

D = datetime.date


def emp(hire, hours=40, status="active", **kw):
    d = {"hire": hire, "hours": hours, "status": status}
    d.update(kw)
    return d


def test_plans_constant():
    assert PLANS["medical"] == {"rule": "month_start", "days": 60, "min_hours": 30}
    assert PLANS["dental"]["days"] == 90
    assert PLANS["life"]["rule"] == "immediate"
    assert PLANS["retirement"]["months"] == 6


def test_immediate():
    assert eligibility_date(D(2024, 5, 17), "life") == D(2024, 5, 17)


def test_month_start_rounds_up():
    assert eligibility_date(D(2024, 1, 2), "medical") == D(2024, 4, 1)
    assert eligibility_date(D(2024, 1, 15), "medical") == D(2024, 4, 1)
    assert eligibility_date(D(2024, 1, 31), "medical") == D(2024, 4, 1)
    assert eligibility_date(D(2024, 11, 3), "medical") == D(2025, 2, 1)
    assert eligibility_date(D(2024, 1, 3), "dental") == D(2024, 5, 1)


def test_month_start_exactly_first_stays():
    assert eligibility_date(D(2024, 1, 1), "medical") == D(2024, 3, 1)
    assert eligibility_date(D(2024, 1, 31), "dental") == D(2024, 5, 1)
    assert eligibility_date(D(2024, 2, 2), "dental") == D(2024, 6, 1)
    assert eligibility_date(D(2024, 1, 2), "dental") == D(2024, 4, 1)
    assert eligibility_date(D(2023, 11, 2), "medical") == D(2024, 1, 1)


def test_anniversary_clamps_to_month_end():
    assert eligibility_date(D(2024, 8, 31), "retirement") == D(2025, 2, 28)
    assert eligibility_date(D(2023, 8, 31), "retirement") == D(2024, 2, 29)
    assert eligibility_date(D(2024, 1, 31), "retirement") == D(2024, 7, 31)
    assert eligibility_date(D(2024, 3, 31), "retirement") == D(2024, 9, 30)
    assert eligibility_date(D(2024, 10, 15), "retirement") == D(2025, 4, 15)


def test_rehire_window_inclusive():
    term = D(2024, 1, 1)
    hire = term + datetime.timedelta(days=90)
    assert eligibility_date(hire, "medical", term) == hire
    assert eligibility_date(hire, "retirement", term) == hire
    assert eligibility_date(D(2024, 4, 2), "retirement", term) == D(2024, 10, 2)
    assert eligibility_date(D(2024, 4, 2), "medical", term) == D(2024, 6, 1)
    assert eligibility_date(D(2024, 1, 1), "dental", D(2024, 1, 1)) == D(2024, 1, 1)


def test_rehire_prior_term_after_hire():
    with pytest.raises(ValueError):
        eligibility_date(D(2024, 1, 1), "medical", D(2024, 2, 1))


def test_unknown_plan():
    with pytest.raises(KeyError):
        eligibility_date(D(2024, 1, 1), "gym")


def test_enrollment_deadline():
    assert enrollment_deadline(D(2024, 1, 2), "medical") == D(2024, 5, 1)
    assert enrollment_deadline(D(2024, 1, 15), "life") == D(2024, 2, 14)
    assert enrollment_deadline(D(2024, 8, 31), "retirement") == D(2025, 3, 30)
    assert enrollment_deadline(D(2024, 4, 2), "medical", D(2024, 3, 1)) == D(2024, 5, 2)


def test_is_eligible_dates_inclusive():
    e = emp(D(2024, 1, 2))
    assert not is_eligible(e, "medical", D(2024, 3, 31))
    assert is_eligible(e, "medical", D(2024, 4, 1))
    assert is_eligible(e, "medical", D(2025, 1, 1))
    assert is_eligible(e, "life", D(2024, 1, 2))
    assert not is_eligible(e, "life", D(2024, 1, 1))


def test_hours_threshold_inclusive():
    assert is_eligible(emp(D(2020, 1, 1), hours=30), "medical", D(2024, 1, 1))
    assert not is_eligible(emp(D(2020, 1, 1), hours=29.5), "medical", D(2024, 1, 1))
    assert is_eligible(emp(D(2020, 1, 1), hours=20), "retirement", D(2024, 1, 1))
    assert not is_eligible(emp(D(2020, 1, 1), hours=19), "retirement", D(2024, 1, 1))
    assert is_eligible(emp(D(2020, 1, 1), hours=0), "life", D(2024, 1, 1))


def test_status_rules():
    assert is_eligible(emp(D(2020, 1, 1), status="leave"), "medical", D(2024, 1, 1))
    assert not is_eligible(emp(D(2020, 1, 1), status="terminated"), "life", D(2024, 1, 1))
    with pytest.raises(ValueError):
        is_eligible(emp(D(2020, 1, 1), status="retired"), "life", D(2024, 1, 1))


def test_is_eligible_with_prior_term():
    e = emp(D(2024, 6, 1), prior_term=D(2024, 3, 20))
    assert is_eligible(e, "medical", D(2024, 6, 1))
    assert is_eligible(e, "retirement", D(2024, 6, 1))
    e2 = emp(D(2024, 6, 1), prior_term=D(2023, 1, 1))
    assert not is_eligible(e2, "medical", D(2024, 6, 1))


def test_eligible_plans_sorted():
    e = emp(D(2024, 1, 2), hours=25)
    assert eligible_plans(e, D(2024, 1, 2)) == ["life"]
    assert eligible_plans(e, D(2024, 7, 2)) == ["life", "retirement"]
    full = emp(D(2024, 1, 2))
    assert eligible_plans(full, D(2024, 3, 31)) == ["life"]
    assert eligible_plans(full, D(2024, 4, 1)) == ["dental", "life", "medical"]
    assert eligible_plans(full, D(2024, 7, 2)) == ["dental", "life", "medical", "retirement"]
    assert eligible_plans(emp(D(2024, 1, 2), status="terminated"), D(2030, 1, 1)) == []
