"""Supplier payment terms such as "2/10 net 30" or "net 15 EOM" (money in integer cents)."""
import re
from datetime import date, timedelta
from fractions import Fraction

_RE = re.compile(r"^(?:(\d+(?:\.\d+)?)/(\d+) )?net (\d+)( eom)?$", re.IGNORECASE)


def parse_terms(text):
    """-> {"discount_pct": float|None, "discount_days": int|None, "net_days": int, "eom": bool}."""
    m = _RE.match(text.strip())
    if not m:
        raise ValueError("bad terms %r" % (text,))
    pct, days, net, eom = m.groups()
    net = int(net)
    if pct is None:
        return {"discount_pct": None, "discount_days": None, "net_days": net, "eom": bool(eom)}
    pct_f = float(pct)
    days = int(days)
    if not 0 < pct_f < 100 or days >= net:
        raise ValueError("bad discount in %r" % (text,))
    return {"discount_pct": pct_f, "discount_days": days, "net_days": net, "eom": bool(eom)}


def _month_end(d):
    if d.month == 12:
        return date(d.year, 12, 31)
    return date(d.year, d.month + 1, 1) - timedelta(days=1)


def _base(invoice_date, terms):
    return _month_end(invoice_date) if terms["eom"] else invoice_date


def due_date(invoice_date, terms):
    """Counting starts at the invoice date, or at the last day of the invoice month for EOM terms."""
    return _base(invoice_date, terms) + timedelta(days=terms["net_days"])


def discount_deadline(invoice_date, terms):
    """Last day on which the discount can be taken (same counting start as due_date); None without discount."""
    if terms["discount_pct"] is None:
        return None
    return _base(invoice_date, terms) + timedelta(days=terms["discount_days"])


def _half_up(x):
    return int((x + Fraction(1, 2)) // 1)


def discount_amount(amount, terms):
    if terms["discount_pct"] is None:
        return 0
    return _half_up(Fraction(amount) * Fraction(str(terms["discount_pct"])) / 100)


def amount_due(amount, invoice_date, pay_date, terms):
    """Amount to pay on pay_date: discounted when pay_date <= discount deadline (inclusive), else full."""
    if pay_date < invoice_date:
        raise ValueError("payment before invoice date")
    dl = discount_deadline(invoice_date, terms)
    if dl is not None and pay_date <= dl:
        return amount - discount_amount(amount, terms)
    return amount


def is_late(invoice_date, pay_date, terms):
    """True when pay_date is after the due date (paying ON the due date is not late)."""
    return pay_date > due_date(invoice_date, terms)


def annualized_cost(terms):
    """Yearly cost (in percent, rounded to 2 decimals) of skipping the discount:
    pct / (100 - pct) * 365 / (net_days - discount_days) * 100. None when there is no discount."""
    if terms["discount_pct"] is None:
        return None
    p = Fraction(str(terms["discount_pct"]))
    x = p / (100 - p) * Fraction(365, terms["net_days"] - terms["discount_days"]) * 100
    return round(float(x), 2)


def best_pay_date(invoice_date, terms):
    """The discount deadline when there is a discount, else the due date."""
    dl = discount_deadline(invoice_date, terms)
    return dl if dl is not None else due_date(invoice_date, terms)
