"""Subscription proration. Money in integer cents, dates are datetime.date."""
from datetime import date, timedelta


def is_leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_in_month(year, month):
    if not 1 <= month <= 12:
        raise ValueError("month out of range")
    if month == 2:
        return 29 if is_leap(year) else 28
    return 30 if month in (4, 6, 9, 11) else 31


def _share(cents, days, total_days):
    """cents * days / total_days rounded half up (pure integer maths)."""
    return (2 * cents * days + total_days) // (2 * total_days)


def _check_price(cents):
    if cents < 0:
        raise ValueError("negative price")


def prorated_charge(monthly_cents, start):
    """Charge from `start` (inclusive) to the end of its month (inclusive)."""
    _check_price(monthly_cents)
    dim = days_in_month(start.year, start.month)
    remaining = dim - start.day + 1
    return _share(monthly_cents, remaining, dim)


def cancel_refund(monthly_cents, cancel_date):
    """Refund for the days AFTER the cancel date; the cancel day itself is used."""
    _check_price(monthly_cents)
    dim = days_in_month(cancel_date.year, cancel_date.month)
    unused = dim - cancel_date.day
    return _share(monthly_cents, unused, dim)


def plan_change_due(old_cents, new_cents, change_date):
    """Net amount due when the plan changes on change_date (the new plan applies
    from that day): prorated new price minus prorated old price (may be < 0)."""
    return prorated_charge(new_cents, change_date) - prorated_charge(old_cents, change_date)


def first_invoice(monthly_cents, start, trial_days=0):
    """Free trial of trial_days, then prorated billing from the first paid day."""
    if trial_days < 0:
        raise ValueError("negative trial")
    billing_start = start + timedelta(days=trial_days)
    return {"billing_start": billing_start,
            "amount": prorated_charge(monthly_cents, billing_start)}


def next_renewal(billing_start):
    """First day of the month after billing_start."""
    if billing_start.month == 12:
        return date(billing_start.year + 1, 1, 1)
    return date(billing_start.year, billing_start.month + 1, 1)
