"""Library / equipment loans: due dates, late days and fines (dates are ISO strings YYYY-MM-DD)."""
from datetime import date, timedelta


def _d(text):
    return date.fromisoformat(text)


def due_date(out, loan_days=14):
    """Due date (ISO string) of an item lent on `out`."""
    return (_d(out) + timedelta(days=loan_days)).isoformat()


def _cfg(loan, policy):
    if policy and loan.get("category") in policy:
        return policy[loan["category"]]
    return {}


def days_late(loan, today, loan_days=14, policy=None):
    """Whole days past the due date: until `returned` if given, else until `today`; never negative."""
    days = _cfg(loan, policy).get("days", loan_days)
    due = _d(loan["out"]) + timedelta(days=days)
    end = _d(loan["returned"]) if loan.get("returned") else _d(today)
    return max(0, (end - due).days)


def fine_cents(loan, today, rate_cents=25, loan_days=14, policy=None, grace_days=0):
    if grace_days < 0:
        raise ValueError("negative grace_days")
    cfg = _cfg(loan, policy)
    late = days_late(loan, today, loan_days, policy)
    if late <= grace_days:
        return 0
    fine = late * cfg.get("rate_cents", rate_cents)
    if cfg.get("cap_cents") is not None:
        fine = min(fine, cfg["cap_cents"])
    return fine


def member_fines(loans, today, rate_cents=25, loan_days=14, policy=None, grace_days=0):
    """Total fine per member (members with no fine appear with 0), in order of first appearance."""
    out = {}
    for loan in loans:
        out[loan["member"]] = out.get(loan["member"], 0) + fine_cents(
            loan, today, rate_cents, loan_days, policy, grace_days)
    return out


def overdue_report(loans, today, rate_cents=25, loan_days=14, policy=None, grace_days=0):
    """Unreturned loans that are late, most late first (ties by item name)."""
    if grace_days < 0:
        raise ValueError("negative grace_days")
    rows = []
    for loan in loans:
        if loan.get("returned"):
            continue
        late = days_late(loan, today, loan_days, policy)
        if late > grace_days:
            rows.append({"item": loan["item"], "member": loan["member"], "days_late": late,
                         "fine_cents": fine_cents(loan, today, rate_cents, loan_days, policy, grace_days)})
    rows.sort(key=lambda r: (-r["days_late"], r["item"]))
    return rows
