"""Benefit eligibility from hire date and waiting-period rules."""
import calendar
import datetime

PLANS = {
    "medical": {"rule": "month_start", "days": 60, "min_hours": 30},
    "dental": {"rule": "month_start", "days": 90, "min_hours": 30},
    "life": {"rule": "immediate", "min_hours": 0},
    "retirement": {"rule": "anniversary", "months": 6, "min_hours": 20},
}
REHIRE_WINDOW_DAYS = 90
ENROLL_DAYS = 30
_STATUSES = ("active", "leave", "terminated")


def _add_months(d, k):
    total = d.year * 12 + (d.month - 1) + k
    y, m = divmod(total, 12)
    m += 1
    return datetime.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _month_start_on_or_after(c):
    if c.day == 1:
        return c
    return _add_months(c.replace(day=1), 1)


def eligibility_date(hire, plan, prior_term=None):
    cfg = PLANS[plan]
    if prior_term is not None:
        gap = (hire - prior_term).days
        if gap < 0:
            raise ValueError("prior_term is after hire")
        if gap <= REHIRE_WINDOW_DAYS:
            return hire
    rule = cfg["rule"]
    if rule == "immediate":
        return hire
    if rule == "month_start":
        return _month_start_on_or_after(hire + datetime.timedelta(days=cfg["days"]))
    return _add_months(hire, cfg["months"])


def enrollment_deadline(hire, plan, prior_term=None):
    return eligibility_date(hire, plan, prior_term) + datetime.timedelta(days=ENROLL_DAYS)


def is_eligible(emp, plan, on):
    if emp["status"] not in _STATUSES:
        raise ValueError("bad status")
    cfg = PLANS[plan]
    if emp["status"] == "terminated":
        return False
    if emp["hours"] < cfg["min_hours"]:
        return False
    return on >= eligibility_date(emp["hire"], plan, emp.get("prior_term"))


def eligible_plans(emp, on):
    return sorted(p for p in PLANS if is_eligible(emp, p, on))
