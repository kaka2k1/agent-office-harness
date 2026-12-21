"""VAT helpers for VAT-inclusive prices (integer cents, integer percent rates)."""


def _div_round(num, den):
    """num / den rounded half away from zero (den > 0)."""
    sign = -1 if num < 0 else 1
    return sign * ((2 * abs(num) + den) // (2 * den))


def net_of(gross, rate):
    if rate < 0:
        raise ValueError("rate must be >= 0")
    return _div_round(gross * 100, 100 + rate)


def vat_of(gross, rate):
    return gross - net_of(gross, rate)


def gross_from_net(net, rate):
    if rate < 0:
        raise ValueError("rate must be >= 0")
    return net + _div_round(net * rate, 100)


def breakdown(lines):
    groups = {}
    for ln in lines:
        groups[ln["rate"]] = groups.get(ln["rate"], 0) + ln["gross"]
    rows = []
    for rate in sorted(groups):
        gross = groups[rate]
        net = net_of(gross, rate)
        rows.append({"rate": rate, "gross": gross, "net": net, "vat": gross - net})
    totals = {k: sum(r[k] for r in rows) for k in ("gross", "net", "vat")}
    return {"rows": rows, "totals": totals}


def line_split(lines):
    """Per-line (net, vat) that add up exactly to the per-rate group figures."""
    result = [None] * len(lines)
    by_rate = {}
    for i, ln in enumerate(lines):
        if ln["gross"] < 0:
            raise ValueError("line_split needs non-negative gross")
        by_rate.setdefault(ln["rate"], []).append(i)
    for rate, idxs in by_rate.items():
        den = 100 + rate
        nets = {i: lines[i]["gross"] * 100 // den for i in idxs}
        rems = {i: lines[i]["gross"] * 100 % den for i in idxs}
        group_net = net_of(sum(lines[i]["gross"] for i in idxs), rate)
        extra = group_net - sum(nets.values())
        for i in sorted(idxs, key=lambda i: (-rems[i], i))[:extra]:
            nets[i] += 1
        for i in idxs:
            result[i] = (nets[i], lines[i]["gross"] - nets[i])
    return result
