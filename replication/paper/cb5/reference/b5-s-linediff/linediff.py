def diff(a, b):
    a, b = list(a), list(b)
    n, m = len(a), len(b)
    L = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            if a[i] == b[j]:
                L[i][j] = L[i + 1][j + 1] + 1
            else:
                L[i][j] = max(L[i + 1][j], L[i][j + 1])
    ops = []
    i = j = 0
    while i < n and j < m:
        if a[i] == b[j]:
            ops.append(("=", a[i]))
            i += 1
            j += 1
        elif L[i + 1][j] >= L[i][j + 1]:
            ops.append(("-", a[i]))
            i += 1
        else:
            ops.append(("+", b[j]))
            j += 1
    ops.extend(("-", x) for x in a[i:])
    ops.extend(("+", x) for x in b[j:])
    return ops


def apply(a, ops):
    out = []
    i = 0
    for op, line in ops:
        if op in ("=", "-"):
            if i >= len(a) or a[i] != line:
                raise ValueError("patch does not match the original")
            i += 1
            if op == "=":
                out.append(line)
        elif op == "+":
            out.append(line)
        else:
            raise ValueError("bad op %r" % (op,))
    if i != len(a):
        raise ValueError("patch does not cover the original")
    return out


def stats(ops):
    r = {"added": 0, "removed": 0, "unchanged": 0}
    for op, _ in ops:
        r[{"+": "added", "-": "removed", "=": "unchanged"}[op]] += 1
    return r


def hunks(ops, context=3):
    if isinstance(context, bool) or not isinstance(context, int) or context < 0:
        raise ValueError("context must be an int >= 0")
    changed = [k for k, (op, _) in enumerate(ops) if op != "="]
    if not changed:
        return []
    # group changed positions: merge when the equal lines between them <= 2*context
    groups = [[changed[0], changed[0]]]
    for k in changed[1:]:
        if k - groups[-1][1] - 1 <= 2 * context:
            groups[-1][1] = k
        else:
            groups.append([k, k])
    # precompute a/b line counters before each op index
    a_before, b_before = [], []
    ca = cb = 0
    for op, _ in ops:
        a_before.append(ca)
        b_before.append(cb)
        if op in ("=", "-"):
            ca += 1
        if op in ("=", "+"):
            cb += 1
    out = []
    for first, last in groups:
        lo = max(0, first - context)
        hi = min(len(ops) - 1, last + context)
        seg = ops[lo:hi + 1]
        a_len = sum(1 for op, _ in seg if op in ("=", "-"))
        b_len = sum(1 for op, _ in seg if op in ("=", "+"))
        a_start = a_before[lo] + 1 if a_len else a_before[lo]
        b_start = b_before[lo] + 1 if b_len else b_before[lo]
        out.append({"a_start": a_start, "a_len": a_len, "b_start": b_start, "b_len": b_len, "ops": list(seg)})
    return out


def render(hunk_list):
    lines = []
    for h in hunk_list:
        lines.append("@@ -%d,%d +%d,%d @@" % (h["a_start"], h["a_len"], h["b_start"], h["b_len"]))
        for op, line in h["ops"]:
            lines.append(({"=": " ", "-": "-", "+": "+"}[op]) + line)
    return "\n".join(lines)
