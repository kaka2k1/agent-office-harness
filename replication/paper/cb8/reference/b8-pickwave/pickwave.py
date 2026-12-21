"""Lap wave lay hang (pick wave) cho kho: gom don vao cac dot lay hang."""


def order_lines(order):
    """So dong hang co qty > 0."""
    return sum(1 for ln in order["lines"] if ln["qty"] > 0)


def order_weight(order):
    """Tong khoi luong (gram) cua cac dong qty > 0."""
    return sum(ln["qty"] * ln["unit_weight_g"] for ln in order["lines"] if ln["qty"] > 0)


def is_oversize(order, max_lines, max_weight_g):
    return order_lines(order) > max_lines or order_weight(order) > max_weight_g


def _fits(lines, weight, order, max_lines, max_weight_g):
    return (lines + order_lines(order) <= max_lines
            and weight + order_weight(order) <= max_weight_g)


def _new_wave(number, oversize=False):
    return {"wave": number, "orders": [], "lines": 0, "weight_g": 0, "oversize": oversize}


def _add(wave, order):
    wave["orders"].append(order["id"])
    wave["lines"] += order_lines(order)
    wave["weight_g"] += order_weight(order)


def build_waves(orders, max_lines, max_weight_g):
    if max_lines < 1 or max_weight_g < 1:
        raise ValueError("limits must be >= 1")
    ids = [o["id"] for o in orders]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate order id")
    ordered = sorted(orders, key=lambda o: (o["priority"], o["id"]))
    waves = []
    current = None
    for order in ordered:
        if order_lines(order) == 0:
            continue
        if is_oversize(order, max_lines, max_weight_g):
            wave = _new_wave(len(waves) + 1, oversize=True)
            _add(wave, order)
            waves.append(wave)
            current = None
            continue
        if current is not None and _fits(current["lines"], current["weight_g"], order,
                                         max_lines, max_weight_g):
            _add(current, order)
        else:
            current = _new_wave(len(waves) + 1)
            _add(current, order)
            waves.append(current)
    return waves


def pick_list(orders):
    """Gop so luong theo sku (bo qua qty <= 0), sap theo sku: [(sku, qty), ...]."""
    totals = {}
    for order in orders:
        for ln in order["lines"]:
            if ln["qty"] > 0:
                totals[ln["sku"]] = totals.get(ln["sku"], 0) + ln["qty"]
    return sorted(totals.items())


def summary(waves):
    return {
        "waves": len(waves),
        "orders": sum(len(w["orders"]) for w in waves),
        "oversize_waves": sum(1 for w in waves if w["oversize"]),
        "max_weight_g": max((w["weight_g"] for w in waves), default=0),
    }
