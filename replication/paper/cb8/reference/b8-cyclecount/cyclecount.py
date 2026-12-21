"""Kiem ke dinh ky (cycle count): doi chieu ton he thong voi so dem thuc te."""

STATUSES = ("match", "adjust", "recount", "investigate")


def within_tolerance(diff, system_qty, unit_cost_cents, abs_tol=2, pct_tol=2, value_cap_cents=5000):
    """Chenh lech chap nhan duoc neu: (|diff| <= abs_tol hoac |diff|*100 <= system_qty*pct_tol)
    va gia tri |diff|*don_gia <= value_cap_cents."""
    d = abs(diff)
    qty_ok = d <= abs_tol or d * 100 <= system_qty * pct_tol
    return qty_ok and d * unit_cost_cents <= value_cap_cents


def classify(item, abs_tol=2, pct_tol=2, value_cap_cents=5000):
    system = item["system_qty"]
    cost = item["unit_cost_cents"]
    if system < 0 or item["counted_qty"] < 0 or cost < 0:
        raise ValueError("negative value for " + item["sku"])
    final = item["counted_qty"]
    recount = item.get("recount_qty")
    if final != system and not within_tolerance(final - system, system, cost, abs_tol, pct_tol, value_cap_cents):
        if recount is None:
            return {"sku": item["sku"], "status": "recount", "final_qty": None, "delta": None}
        if recount < 0:
            raise ValueError("negative recount for " + item["sku"])
        final = recount
        if final != system and not within_tolerance(final - system, system, cost, abs_tol, pct_tol, value_cap_cents):
            return {"sku": item["sku"], "status": "investigate", "final_qty": final, "delta": final - system}
    delta = final - system
    return {"sku": item["sku"], "status": "match" if delta == 0 else "adjust", "final_qty": final, "delta": delta}


def accuracy_pct(matches, total):
    """Ti le khop dung, lam tron half up 1 chu so thap phan; None neu total == 0."""
    if total == 0:
        return None
    tenths = (matches * 2000 + total) // (2 * total)
    return tenths / 10


def reconcile(items, abs_tol=2, pct_tol=2, value_cap_cents=5000):
    skus = [it["sku"] for it in items]
    if len(set(skus)) != len(skus):
        raise ValueError("duplicate sku")
    results = [classify(it, abs_tol, pct_tol, value_cap_cents) for it in items]
    by_status = {s: sorted(r["sku"] for r in results if r["status"] == s) for s in STATUSES}
    cost = {it["sku"]: it["unit_cost_cents"] for it in items}
    adjustments = [{"sku": r["sku"], "delta": r["delta"], "value_cents": r["delta"] * cost[r["sku"]]}
                   for r in results if r["status"] == "adjust"]
    shrink = -sum(a["value_cents"] for a in adjustments if a["value_cents"] < 0)
    gain = sum(a["value_cents"] for a in adjustments if a["value_cents"] > 0)
    return {
        "results": results,
        "by_status": by_status,
        "adjustments": adjustments,
        "shrink_cents": shrink,
        "gain_cents": gain,
        "net_cents": gain - shrink,
        "accuracy_pct": accuracy_pct(len(by_status["match"]), len(items)),
    }
