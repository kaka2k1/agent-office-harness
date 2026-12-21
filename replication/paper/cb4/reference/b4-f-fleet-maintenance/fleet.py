"""Fleet maintenance reminders based on odometer kilometres and elapsed days."""


def _last_km(vehicle, rule):
    return vehicle.get("last_service", {}).get(rule["name"], 0)


def _last_day(vehicle, rule):
    return vehicle.get("last_service_day", {}).get(rule["name"], 0)


def km_since(vehicle, rule):
    return vehicle["odometer_km"] - _last_km(vehicle, rule)


def km_remaining(vehicle, rule):
    """Km left until the rule is due (negative = overdue); None without every_km."""
    if rule.get("every_km") is None:
        return None
    return rule["every_km"] - km_since(vehicle, rule)


def days_remaining(vehicle, rule, today):
    if rule.get("every_days") is None or today is None:
        return None
    return rule["every_days"] - (today - _last_day(vehicle, rule))


def _due_km(vehicle, rule):
    return rule.get("every_km") is not None and km_since(vehicle, rule) >= rule["every_km"]


def _due_days(vehicle, rule, today):
    rem = days_remaining(vehicle, rule, today)
    return rem is not None and rem <= 0


def is_due(vehicle, rule, today=None):
    return _due_km(vehicle, rule) or _due_days(vehicle, rule, today)


def due_items(vehicle, rules, today=None):
    return [r["name"] for r in rules if is_due(vehicle, r, today)]


def due_reasons(vehicle, rules, today=None):
    out = {}
    for r in rules:
        k = _due_km(vehicle, r)
        d = _due_days(vehicle, r, today)
        if k and d:
            out[r["name"]] = "both"
        elif k:
            out[r["name"]] = "km"
        elif d:
            out[r["name"]] = "days"
    return out


def service(vehicle, name, today=None):
    """Record that rule `name` was serviced now."""
    vehicle.setdefault("last_service", {})[name] = vehicle["odometer_km"]
    if today is not None:
        vehicle.setdefault("last_service_day", {})[name] = today
    return vehicle


def next_due(vehicle, rules):
    """(name, km_remaining) of the most urgent rule; ties -> earlier rule."""
    best = None
    for r in rules:
        rem = km_remaining(vehicle, r)
        if rem is None:
            continue
        if best is None or rem < best[1]:
            best = (r["name"], rem)
    return best


def days_until_due(vehicle, rule, today, km_per_day=None):
    cands = []
    d = days_remaining(vehicle, rule, today)
    if d is not None:
        cands.append(d)
    k = km_remaining(vehicle, rule)
    if k is not None and km_per_day is not None and km_per_day > 0:
        cands.append(-(-k // km_per_day))
    return min(cands) if cands else None


def next_due_days(vehicle, rules, today, km_per_day=None):
    best = None
    for r in rules:
        d = days_until_due(vehicle, r, today, km_per_day)
        if d is None:
            continue
        if best is None or d < best[1]:
            best = (r["name"], d)
    return best


def fleet_due(vehicles, rules, today=None):
    """{vehicle_id: [due rule names]} for vehicles with something due, ids ascending."""
    out = {}
    for v in sorted(vehicles, key=lambda x: x["id"]):
        items = due_items(v, rules, today)
        if items:
            out[v["id"]] = items
    return out


def summary(vehicles, rules, today=None):
    due = fleet_due(vehicles, rules, today)
    by_rule = {}
    for items in due.values():
        for name in items:
            by_rule[name] = by_rule.get(name, 0) + 1
    return {
        "due_count": sum(len(i) for i in due.values()),
        "vehicles_due": list(due),
        "by_rule": by_rule,
    }
