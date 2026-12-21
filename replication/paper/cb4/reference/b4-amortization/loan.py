"""Loan amortisation schedule (all money in integer cents)."""
import math
from fractions import Fraction


def _half_up(x):
    """Round a Fraction/number to the nearest int, .5 goes UP."""
    return int(math.floor(Fraction(x) + Fraction(1, 2)))


def _check(principal, annual_rate_pct, months):
    if principal <= 0 or months <= 0 or annual_rate_pct < 0:
        raise ValueError("invalid loan parameters")


def monthly_payment(principal, annual_rate_pct, months):
    """Fixed monthly payment in cents (annuity formula), rounded half up."""
    _check(principal, annual_rate_pct, months)
    if annual_rate_pct == 0:
        return _half_up(Fraction(principal, months))
    r = annual_rate_pct / 1200.0
    return _half_up(Fraction(principal * r / (1 - (1 + r) ** -months)))


def _interest(balance, annual_rate_pct):
    return _half_up(Fraction(balance) * Fraction(str(annual_rate_pct)) / 1200)


def _run(principal, annual_rate_pct, months, extra):
    pay = monthly_payment(principal, annual_rate_pct, months) + extra
    balance = principal
    rows = []
    for n in range(1, months + 1):
        interest = _interest(balance, annual_rate_pct)
        payment = pay
        if n == months or payment >= balance + interest:
            payment = balance + interest
        princ = payment - interest
        balance -= princ
        rows.append({"n": n, "payment": payment, "interest": interest,
                     "principal": princ, "balance": balance})
        if balance == 0:
            break
    return rows


def schedule(principal, annual_rate_pct, months):
    """List of rows {n, payment, interest, principal, balance}."""
    _check(principal, annual_rate_pct, months)
    return _run(principal, annual_rate_pct, months, 0)


def payoff_with_extra(principal, annual_rate_pct, months, extra):
    """Same as schedule() but every month pays `extra` cents more."""
    _check(principal, annual_rate_pct, months)
    if extra < 0:
        raise ValueError("extra must be >= 0")
    return _run(principal, annual_rate_pct, months, extra)


def total_interest(rows):
    return sum(r["interest"] for r in rows)


def balance_after(principal, annual_rate_pct, months, k):
    """Remaining balance after k payments (k=0 -> principal)."""
    if k < 0 or k > months:
        raise ValueError("k out of range")
    if k == 0:
        _check(principal, annual_rate_pct, months)
        return principal
    rows = schedule(principal, annual_rate_pct, months)
    if k >= len(rows):
        return 0
    return rows[k - 1]["balance"]
