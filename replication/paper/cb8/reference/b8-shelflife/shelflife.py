"""Quan ly han su dung (shelf life) cho hang tuoi song: nhan hang, giam gia, huy."""
from datetime import date

MARKDOWN_PCT_LEFT = 25
MARKDOWN_OFF = 30
LAST_DAY_OFF = 50


def _d(text):
    return date.fromisoformat(text)


def remaining_days(expires, today):
    """So ngay con lai tu today den ngay het han (am neu da qua han)."""
    return (_d(expires) - _d(today)).days


def total_days(produced, expires):
    n = (_d(expires) - _d(produced)).days
    if n <= 0:
        raise ValueError("expires must be after produced")
    return n


def accept_on_receipt(produced, expires, received, min_pct=60):
    """Nhan hang neu phan tram vong doi con lai khi nhan >= min_pct (so sanh so nguyen)."""
    if not 0 <= min_pct <= 100:
        raise ValueError("min_pct out of range")
    total = total_days(produced, expires)
    left = remaining_days(expires, received)
    return left * 100 >= min_pct * total


def status(produced, expires, today):
    total = total_days(produced, expires)
    left = remaining_days(expires, today)
    if left < 0:
        return "expired"
    if left == 0:
        return "last_day"
    if left * 100 <= MARKDOWN_PCT_LEFT * total:
        return "markdown"
    return "ok"


def markdown_price(price_cents, state):
    """Gia sau giam: markdown -30%, last_day -50%, lam tron half up ve xu; expired -> None."""
    if state == "expired":
        return None
    off = {"ok": 0, "markdown": MARKDOWN_OFF, "last_day": LAST_DAY_OFF}[state]
    return (price_cents * (100 - off) + 50) // 100


def review(items, today):
    """Tong hop ton kho theo tinh trang han dung."""
    seen = set()
    result = {"ok": [], "markdown": [], "last_day": [], "expired": [],
              "write_off_cents": 0, "sellable_value_cents": 0}
    for it in items:
        if it["sku"] in seen:
            raise ValueError("duplicate sku " + it["sku"])
        seen.add(it["sku"])
        if it["qty"] < 0:
            raise ValueError("negative qty")
        st = status(it["produced"], it["expires"], today)
        result[st].append(it["sku"])
        if st == "expired":
            result["write_off_cents"] += it["qty"] * it["cost_cents"]
        else:
            result["sellable_value_cents"] += it["qty"] * markdown_price(it["price_cents"], st)
    for key in ("ok", "markdown", "last_day", "expired"):
        result[key].sort()
    return result
