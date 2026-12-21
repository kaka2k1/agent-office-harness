"""Vendor contract renewal and notice tracking."""
import calendar
import datetime

_ONE = datetime.timedelta(days=1)


def add_months(d, k):
    total = d.year * 12 + (d.month - 1) + k
    y, m = divmod(total, 12)
    m += 1
    return datetime.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def term_end(start, months):
    return add_months(start, months) - _ONE


def terms(contract, upto):
    out = []
    start = contract["start"]
    months = contract["term_months"]
    while start <= upto:
        end = term_end(start, months)
        out.append((start, end))
        if not contract["auto_renew"]:
            break
        start = end + _ONE
        months = contract["renewal_months"]
    return out


def current_term(contract, on):
    for start, end in terms(contract, on):
        if start <= on <= end:
            return start, end
    return None


def notice_deadline(term_end_date, notice_days):
    return term_end_date - datetime.timedelta(days=notice_days)


def status(contract, on):
    if on < contract["start"]:
        return "pending"
    term = current_term(contract, on)
    if term is None:
        return "expired"
    if notice_deadline(term[1], contract["notice_days"]) <= on:
        return "expiring"
    return "active"


def effective_end(contract, notice_given):
    if notice_given < contract["start"]:
        raise ValueError("notice before the contract starts")
    term = current_term(contract, notice_given)
    if term is None:
        raise ValueError("contract already expired")
    if notice_given <= notice_deadline(term[1], contract["notice_days"]):
        return term[1]
    if not contract["auto_renew"]:
        return term[1]
    return term_end(term[1] + _ONE, contract["renewal_months"])


def due_notices(contracts, on, horizon_days):
    limit = on + datetime.timedelta(days=horizon_days)
    out = []
    for c in contracts:
        term = current_term(c, on)
        if term is None:
            continue
        dl = notice_deadline(term[1], c["notice_days"])
        if on <= dl <= limit:
            out.append((c["id"], dl))
    return sorted(out, key=lambda t: (t[1], t[0]))
