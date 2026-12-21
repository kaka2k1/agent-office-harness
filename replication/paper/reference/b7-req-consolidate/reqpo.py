"""Consolidate purchase requisitions into purchase orders per vendor."""
import datetime


def _validate(reqs):
    for r in reqs:
        if r["qty"] <= 0 or r["unit_price"] < 0:
            raise ValueError("bad qty/price in %s" % r["id"])
        datetime.date.fromisoformat(r["need_by"])


def _vendor_lines(items):
    lines = {}
    for r in items:
        key = (r["sku"], r["unit_price"])
        ln = lines.setdefault(key, {"sku": r["sku"], "unit_price": r["unit_price"], "qty": 0,
                                    "amount": 0, "reqs": [], "_src": []})
        ln["qty"] += r["qty"]
        ln["amount"] = ln["qty"] * ln["unit_price"]
        ln["reqs"].append(r["id"])
        ln["_src"].append(r)
    return [lines[k] for k in sorted(lines)]


def _split(lines, limit):
    if limit is None:
        return [lines] if lines else []
    groups, cur, cur_total = [], [], 0
    for ln in lines:
        if not cur or cur_total + ln["amount"] <= limit:
            cur.append(ln)
            cur_total += ln["amount"]
        else:
            groups.append(cur)
            cur, cur_total = [ln], ln["amount"]
    if cur:
        groups.append(cur)
    return groups


def _make_po(number, vendor, group, limit):
    srcs = [r for ln in group for r in ln["_src"]]
    total = sum(ln["amount"] for ln in group)
    split = {}
    for r in srcs:
        split[r["dept"]] = split.get(r["dept"], 0) + r["qty"] * r["unit_price"]
    return {
        "po": "PO-%03d" % number,
        "vendor": vendor,
        "lines": [{k: v for k, v in ln.items() if k != "_src"} for ln in group],
        "total": total,
        "need_by": min(r["need_by"] for r in srcs),
        "reqs": sorted({r["id"] for r in srcs}),
        "over_limit": limit is not None and total > limit,
        "dept_split": split,
    }


def consolidate(reqs, min_po=0, approval_limit=None):
    _validate(reqs)
    by_vendor = {}
    for r in reqs:
        by_vendor.setdefault(r["vendor"], []).append(r)
    pos, deferred, n = [], [], 0
    for vendor in sorted(by_vendor):
        items = by_vendor[vendor]
        lines = _vendor_lines(items)
        if sum(ln["amount"] for ln in lines) < min_po:
            deferred.extend(r["id"] for r in items)
            continue
        for group in _split(lines, approval_limit):
            n += 1
            pos.append(_make_po(n, vendor, group, approval_limit))
    return pos, sorted(deferred)
