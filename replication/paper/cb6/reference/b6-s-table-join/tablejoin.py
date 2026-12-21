"""SQL-like join of two lists of dict rows."""


def _columns(rows):
    cols = []
    for r in rows:
        for c in r:
            if c not in cols:
                cols.append(c)
    return cols


def join(left, right, on, how="inner", suffixes=("_l", "_r")):
    if how not in ("inner", "left", "right", "outer"):
        raise ValueError("bad how")
    keys = [on] if isinstance(on, str) else list(on)
    if not keys:
        raise ValueError("no join keys")
    for rows in (left, right):
        for r in rows:
            for k in keys:
                if k not in r:
                    raise ValueError("row without key column %r" % k)
    lcols = [c for c in _columns(left) if c not in keys]
    rcols = [c for c in _columns(right) if c not in keys]
    clash = set(lcols) & set(rcols)
    lname = {c: (c + suffixes[0] if c in clash else c) for c in lcols}
    rname = {c: (c + suffixes[1] if c in clash else c) for c in rcols}

    def key_of(r):
        t = tuple(r[k] for k in keys)
        return None if any(v is None for v in t) else t

    def make(lrow, rrow):
        out = {}
        src = lrow if lrow is not None else rrow
        for k in keys:
            out[k] = src[k]
        for c in lcols:
            out[lname[c]] = lrow.get(c) if lrow is not None else None
        for c in rcols:
            out[rname[c]] = rrow.get(c) if rrow is not None else None
        return out

    result = []
    if how in ("inner", "left", "outer"):
        index = {}
        for j, r in enumerate(right):
            k = key_of(r)
            if k is not None:
                index.setdefault(k, []).append(j)
        used = set()
        for l in left:
            k = key_of(l)
            hits = index.get(k, []) if k is not None else []
            if hits:
                for j in hits:
                    used.add(j)
                    result.append(make(l, right[j]))
            elif how != "inner":
                result.append(make(l, None))
        if how == "outer":
            for j, r in enumerate(right):
                if j not in used:
                    result.append(make(None, r))
    else:  # right
        index = {}
        for i, l in enumerate(left):
            k = key_of(l)
            if k is not None:
                index.setdefault(k, []).append(i)
        for r in right:
            k = key_of(r)
            hits = index.get(k, []) if k is not None else []
            if hits:
                for i in hits:
                    result.append(make(left[i], r))
            else:
                result.append(make(None, r))
    return result
