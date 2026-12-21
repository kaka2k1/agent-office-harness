"""Accounts-receivable aging report (amounts in integer cents)."""

BUCKETS = ("current", "1-30", "31-60", "61-90", "90+")


def days_overdue(due, as_of):
    return (as_of - due).days


def bucket_of(days):
    if days <= 0:
        return "current"
    if days <= 30:
        return "1-30"
    if days <= 60:
        return "31-60"
    if days <= 90:
        return "61-90"
    return "90+"


def outstanding(inv):
    return inv["amount"] - inv.get("paid", 0)


def aging_report(invoices, as_of):
    """Rows per customer with open balance, biggest total first."""
    rows = {}
    for inv in invoices:
        open_amt = outstanding(inv)
        if open_amt <= 0:
            continue
        row = rows.setdefault(inv["customer"], dict.fromkeys(BUCKETS, 0))
        row[bucket_of(days_overdue(inv["due"], as_of))] += open_amt
    out = []
    for customer, row in rows.items():
        r = {"customer": customer}
        r.update(row)
        r["total"] = sum(row.values())
        out.append(r)
    out.sort(key=lambda r: (-r["total"], r["customer"]))
    return out


def totals_row(report):
    row = dict.fromkeys(BUCKETS, 0)
    row["total"] = 0
    for r in report:
        for k in BUCKETS:
            row[k] += r[k]
        row["total"] += r["total"]
    return row


def oldest_invoice(invoices, as_of, customer):
    """Id of the customer's open invoice that is most overdue (ties: smallest id)."""
    best = None
    for inv in invoices:
        if inv["customer"] != customer or outstanding(inv) <= 0:
            continue
        key = (-days_overdue(inv["due"], as_of), inv["id"])
        if best is None or key < best[0]:
            best = (key, inv["id"])
    return best[1] if best else None


def overdue_share(report):
    """Fraction (0..1, float) of the total open amount that is overdue (not 'current'); 0.0 if nothing open."""
    tot = sum(r["total"] for r in report)
    if tot == 0:
        return 0.0
    return (tot - sum(r["current"] for r in report)) / tot
