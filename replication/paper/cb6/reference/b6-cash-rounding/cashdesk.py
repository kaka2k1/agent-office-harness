"""Cash-desk settlement with cash rounding (e.g. 5-cent rounding)."""


def round_cash(cents, step=5):
    """Round to a multiple of step; exact halves go away from zero."""
    if step <= 0:
        raise ValueError("step must be positive")
    sign = -1 if cents < 0 else 1
    n = abs(cents)
    return sign * ((2 * n + step) // (2 * step)) * step


def format_cents(cents):
    sign = "-" if cents < 0 else ""
    n = abs(cents)
    return "%s%d.%02d" % (sign, n // 100, n % 100)


def format_signed(cents):
    return ("+" if cents >= 0 else "") + format_cents(cents)


def settle(total, tenders, step=5):
    if total < 0:
        raise ValueError("total must be >= 0")
    noncash = cash = 0
    for t in tenders:
        amount = t["amount"]
        if amount < 0:
            raise ValueError("negative tender")
        if t["type"] == "cash":
            cash += amount
        elif t["type"] in ("card", "voucher"):
            noncash += amount
        else:
            raise ValueError("unknown tender type: %r" % (t["type"],))
    if noncash > total:
        raise ValueError("non-cash tenders exceed the total")
    remaining = total - noncash
    cash_due = round_cash(remaining, step)
    if cash < cash_due:
        raise ValueError("cash tendered is not enough")
    return {"total": total, "noncash": noncash, "remaining": remaining, "cash_due": cash_due,
            "rounding": cash_due - remaining, "tendered": cash, "change": cash - cash_due}


def receipt(result):
    lines = ["TOTAL %s" % format_cents(result["total"])]
    if result["noncash"]:
        lines.append("NON-CASH %s" % format_cents(result["noncash"]))
    if result["rounding"]:
        lines.append("ROUNDING %s" % format_signed(result["rounding"]))
    lines.append("CASH DUE %s" % format_cents(result["cash_due"]))
    lines.append("TENDERED %s" % format_cents(result["tendered"]))
    lines.append("CHANGE %s" % format_cents(result["change"]))
    return lines
