"""Tinh tien hoan tra cho don hang co giam gia toan don, phi nhap kho lai va phi van chuyen."""
from datetime import date

RESTOCK_PCT = 15
NO_SHIPPING_REASONS = ("changed_mind",)


def allocate_discount(discount, subtotals):
    """Chia giam gia toan don cho cac dong theo ty le, phan du chia cho dong co phan le lon nhat."""
    total = sum(subtotals)
    if discount < 0 or discount > total:
        raise ValueError("discount out of range")
    if total == 0:
        return [0] * len(subtotals)
    shares = [discount * s // total for s in subtotals]
    extra = discount - sum(shares)
    order = sorted(range(len(subtotals)), key=lambda i: (-(discount * subtotals[i] % total), i))
    for i in order[:extra]:
        shares[i] += 1
    return shares


class Order:
    def __init__(self, lines, discount_cents=0, shipping_cents=0, delivered_on="2026-01-01", window_days=14):
        skus = [ln["sku"] for ln in lines]
        if len(set(skus)) != len(skus):
            raise ValueError("duplicate sku")
        if any(ln["qty"] < 1 or ln["unit_cents"] < 0 for ln in lines):
            raise ValueError("bad line")
        subtotals = [ln["qty"] * ln["unit_cents"] for ln in lines]
        shares = allocate_discount(discount_cents, subtotals)
        self.qty = {ln["sku"]: ln["qty"] for ln in lines}
        self.net = {ln["sku"]: sub - share for ln, sub, share in zip(lines, subtotals, shares)}
        self.returned = {sku: 0 for sku in self.qty}
        self.refunded = {sku: 0 for sku in self.qty}
        self.shipping_cents = shipping_cents
        self.shipping_refunded = False
        self.delivered_on = date.fromisoformat(delivered_on)
        self.window_days = window_days
        self.total_refunded = 0

    def line_net(self, sku):
        return self.net[sku]

    def outstanding(self):
        return {sku: self.qty[sku] - self.returned[sku] for sku in self.qty}

    def process_return(self, day, items, reason):
        d = date.fromisoformat(day)
        elapsed = (d - self.delivered_on).days
        if elapsed < 0 or elapsed > self.window_days:
            raise ValueError("outside return window")
        if not items:
            raise ValueError("nothing to return")
        seen = set()
        for sku, qty, _opened in items:
            if sku not in self.qty or sku in seen:
                raise ValueError("unknown or repeated sku " + str(sku))
            seen.add(sku)
            if qty < 1 or qty > self.qty[sku] - self.returned[sku]:
                raise ValueError("bad quantity for " + sku)
        refund_items = 0
        fee = 0
        for sku, qty, opened in items:
            cumulative = self.returned[sku] + qty
            amount = self.net[sku] * cumulative // self.qty[sku] - self.refunded[sku]
            refund_items += amount
            if opened and reason != "defective":
                fee += (amount * RESTOCK_PCT + 50) // 100
            self.returned[sku] = cumulative
            self.refunded[sku] += amount
        shipping = 0
        done = all(v == 0 for v in self.outstanding().values())
        if done and not self.shipping_refunded and reason not in NO_SHIPPING_REASONS:
            shipping = self.shipping_cents
            self.shipping_refunded = True
        total = refund_items - fee + shipping
        self.total_refunded += total
        return {"items": refund_items, "fee": fee, "shipping": shipping, "total": total}
