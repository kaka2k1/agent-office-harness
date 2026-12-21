"""Expense report checker: receipts, forbidden categories, daily and monthly caps."""


def _room(used, key, cap):
    return max(0, cap - used.get(key, 0))


def check_report(items, policy):
    daily_caps = policy.get("daily_caps", {})
    monthly_caps = policy.get("monthly_caps", {})
    receipt_over = policy.get("receipt_required_over")
    forbidden = set(policy.get("forbidden", ()))
    daily_used, month_used = {}, {}
    approved, violations, per_item = [], [], {}
    for it in items:
        item_id, amount = it["id"], it["amount"]
        if amount <= 0:
            raise ValueError("amount must be positive: %s" % item_id)
        if item_id in per_item:
            raise ValueError("duplicate item id: %s" % item_id)
        cat, day = it["category"], it["date"]
        codes = []
        paid = amount
        if cat in forbidden:
            codes.append("forbidden")
            paid = 0
        elif receipt_over is not None and amount > receipt_over and not it.get("has_receipt", False):
            codes.append("no_receipt")
            paid = 0
        else:
            if cat in daily_caps:
                key = (day, cat)
                room = _room(daily_used, key, daily_caps[cat])
                if paid > room:
                    paid = room
                    codes.append("over_daily_cap")
                daily_used[key] = daily_used.get(key, 0) + paid
            if cat in monthly_caps:
                key = (day[:7], cat)
                room = _room(month_used, key, monthly_caps[cat])
                if paid > room:
                    paid = room
                    codes.append("over_monthly_cap")
                month_used[key] = month_used.get(key, 0) + paid
        if not codes:
            approved.append(item_id)
        violations.extend((item_id, c) for c in codes)
        per_item[item_id] = paid
    return {"approved": approved, "violations": violations,
            "per_item": per_item, "reimbursable_total": sum(per_item.values())}


def totals_by_category(items, policy):
    result = check_report(items, policy)
    totals = {}
    for it in items:
        totals[it["category"]] = totals.get(it["category"], 0) + result["per_item"][it["id"]]
    return dict(sorted(totals.items()))
