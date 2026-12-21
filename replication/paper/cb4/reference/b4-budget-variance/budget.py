"""Budget vs actual variance analysis. Amounts are integer cents."""
import math
from fractions import Fraction


def _half_up2(frac):
    """Fraction -> float with 2 decimals, half away from zero."""
    x = Fraction(frac) * 100
    if x >= 0:
        n = math.floor(x + Fraction(1, 2))
    else:
        n = -math.floor(-x + Fraction(1, 2))
    return n / 100.0


def _check_kind(kind):
    if kind not in ("expense", "revenue"):
        raise ValueError("kind must be 'expense' or 'revenue'")


def variance(budget, actual, kind):
    """{"amount": actual - budget, "pct": % of budget or None, "status": ...}.

    status: "on_target" when amount == 0; for revenue more than budget is
    "favourable", for expense LESS than budget is "favourable"; else "adverse".
    """
    _check_kind(kind)
    if budget < 0 or actual < 0:
        raise ValueError("amounts must be >= 0")
    amount = actual - budget
    pct = None if budget == 0 else _half_up2(Fraction(amount * 100, budget))
    if amount == 0:
        status = "on_target"
    elif (kind == "revenue") == (amount > 0):
        status = "favourable"
    else:
        status = "adverse"
    return {"amount": amount, "pct": pct, "status": status}


def analyze(lines, tolerance_pct=5):
    """One result per line: name, kind + variance fields + "flag".

    flag is True for an adverse line whose pct is None (budget 0) or whose
    absolute pct is strictly greater than tolerance_pct.
    """
    out = []
    for ln in lines:
        v = variance(ln["budget"], ln["actual"], ln["kind"])
        flag = v["status"] == "adverse" and (v["pct"] is None or abs(v["pct"]) > tolerance_pct)
        row = {"name": ln["name"], "kind": ln["kind"]}
        row.update(v)
        row["flag"] = flag
        out.append(row)
    return out


def summary(lines):
    tot = {"revenue_budget": 0, "revenue_actual": 0, "expense_budget": 0, "expense_actual": 0}
    for ln in lines:
        _check_kind(ln["kind"])
        tot[ln["kind"] + "_budget"] += ln["budget"]
        tot[ln["kind"] + "_actual"] += ln["actual"]
    tot["net_budget"] = tot["revenue_budget"] - tot["expense_budget"]
    tot["net_actual"] = tot["revenue_actual"] - tot["expense_actual"]
    tot["net_variance"] = tot["net_actual"] - tot["net_budget"]
    return tot


def rank_adverse(lines, top=3):
    """Adverse lines by biggest absolute amount; ties by name A-Z; at most `top`."""
    bad = [r for r in analyze(lines) if r["status"] == "adverse"]
    bad.sort(key=lambda r: (-abs(r["amount"]), r["name"]))
    return [r["name"] for r in bad[:top]]


def cumulative(monthly_budget, monthly_actual):
    """Running totals per reported month. Months without an actual yet are not
    compared: only len(monthly_actual) months of budget are used."""
    rows = []
    b = a = 0
    for i, act in enumerate(monthly_actual):
        if i >= len(monthly_budget):
            raise ValueError("more actual months than budget months")
        b += monthly_budget[i]
        a += act
        rows.append({"month": i + 1, "budget": b, "actual": a, "variance": a - b})
    return rows
