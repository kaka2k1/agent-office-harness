"""Customer returns: which items can be refunded and for how much (money in integer cents)."""


def refundable(item, days_since, window=30, windows=None):
    """True if the item may be returned `days_since` days after purchase."""
    if item.get("final_sale"):
        return False
    limit = (windows or {}).get(item.get("category"), window)
    return 0 <= days_since <= limit


def _fee_pct(item, fees):
    pct = (fees or {}).get(item.get("condition", "new"), 0)
    if not 0 <= pct <= 100:
        raise ValueError("fee percent out of range")
    return pct


def restocking_fee(item, fees=None):
    gross = item["price_cents"] * item["qty"]
    return (gross * _fee_pct(item, fees) + 50) // 100


def refund_amount(item, days_since, window=30, fees=None, windows=None):
    if fees:
        for pct in fees.values():
            if not 0 <= pct <= 100:
                raise ValueError("fee percent out of range")
    if not refundable(item, days_since, window, windows):
        return 0
    return item["price_cents"] * item["qty"] - restocking_fee(item, fees)


def process_return(items, days_since, window=30, fees=None, windows=None):
    """Process the items of one order return; sku lists keep the input order."""
    total = 0
    fee_total = 0
    refunded, rejected = [], []
    for item in items:
        if refundable(item, days_since, window, windows):
            total += refund_amount(item, days_since, window, fees, windows)
            fee_total += restocking_fee(item, fees)
            refunded.append(item["sku"])
        else:
            rejected.append(item["sku"])
    return {"refund_cents": total, "refunded": refunded, "rejected": rejected, "fee_cents": fee_total}


def refund_by_sku(items, days_since, window=30, fees=None, windows=None):
    """sku -> refund in cents for every item (0 for rejected items), in input order. Items that share a sku
    are summed."""
    out = {}
    for item in items:
        out[item["sku"]] = out.get(item["sku"], 0) + refund_amount(item, days_since, window, fees, windows)
    return out


def batch_summary(returns, window=30, fees=None, windows=None):
    """returns: list of {"id", "days_since", "items"}."""
    refund = 0
    fee_total = 0
    rejected_items = 0
    for r in returns:
        res = process_return(r["items"], r["days_since"], window, fees, windows)
        refund += res["refund_cents"]
        fee_total += res["fee_cents"]
        rejected_items += len(res["rejected"])
    return {"orders": len(returns), "refund_cents": refund, "rejected_items": rejected_items,
            "fees_cents": fee_total}
