import math


def _check(items, capacity):
    if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity <= 0:
        raise ValueError("capacity must be a positive int")
    seen = set()
    for name, size in items:
        if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
            raise ValueError("size must be a positive int")
        if name in seen:
            raise ValueError("duplicate name")
        seen.add(name)


def pack(items, capacity, strategy="ffd"):
    if strategy not in ("ffd", "bfd"):
        raise ValueError("unknown strategy")
    items = [(n, s) for n, s in items]
    _check(items, capacity)
    rejected = [n for n, s in items if s > capacity]
    order = sorted((i for i, (n, s) in enumerate(items) if s <= capacity),
                   key=lambda i: (-items[i][1], i))
    bins, loads = [], []
    for i in order:
        name, size = items[i]
        target = None
        for b, load in enumerate(loads):
            room = capacity - load
            if room >= size:
                if strategy == "ffd":
                    target = b
                    break
                if target is None or room < capacity - loads[target]:
                    target = b
        if target is None:
            bins.append([])
            loads.append(0)
            target = len(bins) - 1
        bins[target].append(name)
        loads[target] += size
    return {"bins": bins, "loads": loads, "rejected": rejected}


def lower_bound(items, capacity):
    items = [(n, s) for n, s in items]
    _check(items, capacity)
    total = sum(s for _, s in items if s <= capacity)
    return math.ceil(total / capacity) if total else 0


def utilization(result, capacity):
    if not result["loads"]:
        return 0.0
    return sum(result["loads"]) / (capacity * len(result["loads"]))
