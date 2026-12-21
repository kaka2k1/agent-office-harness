"""Version vectors for merging edits that arrive from several devices."""


def normalize(vv):
    out = {}
    for node, count in vv.items():
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError("bad counter for %r" % node)
        if count:
            out[node] = count
    return out


def increment(vv, node):
    out = normalize(vv)
    out[node] = out.get(node, 0) + 1
    return out


def compare(a, b):
    a = normalize(a)
    b = normalize(b)
    a_bigger = False
    b_bigger = False
    for node in set(a) | set(b):
        x = a.get(node, 0)
        y = b.get(node, 0)
        if x > y:
            a_bigger = True
        elif y > x:
            b_bigger = True
    if a_bigger and b_bigger:
        return "concurrent"
    if a_bigger:
        return "after"
    if b_bigger:
        return "before"
    return "equal"


def merge(a, b):
    a = normalize(a)
    b = normalize(b)
    return {n: max(a.get(n, 0), b.get(n, 0)) for n in set(a) | set(b)}


def frontier(vvs):
    vvs = [normalize(v) for v in vvs]
    out = []
    for i, v in enumerate(vvs):
        dominated = False
        for j, w in enumerate(vvs):
            rel = compare(v, w)
            if rel == "before" or (rel == "equal" and j < i):
                dominated = True
                break
        if not dominated:
            out.append(v)
    return out


def _copy_entry(entry):
    return {"vv": normalize(entry["vv"]), "values": list(entry["values"])}


def merge_replicas(local, remote):
    out = {}
    for key in set(local) | set(remote):
        if key not in remote:
            out[key] = _copy_entry(local[key])
        elif key not in local:
            out[key] = _copy_entry(remote[key])
        else:
            l, r = local[key], remote[key]
            rel = compare(r["vv"], l["vv"])
            if rel == "after":
                out[key] = _copy_entry(r)
            elif rel == "before":
                out[key] = _copy_entry(l)
            else:
                out[key] = {
                    "vv": merge(l["vv"], r["vv"]),
                    "values": sorted(set(l["values"]) | set(r["values"])),
                }
    return out
