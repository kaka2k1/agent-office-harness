def _norm(rects):
    out = []
    for x1, y1, x2, y2 in rects:
        a, b = min(x1, x2), max(x1, x2)
        c, d = min(y1, y2), max(y1, y2)
        if a < b and c < d:
            out.append((a, c, b, d))
    return out


def _cells(rects):
    xs = sorted({v for r in rects for v in (r[0], r[2])})
    ys = sorted({v for r in rects for v in (r[1], r[3])})
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
            depth = sum(1 for r in rects if r[0] <= x0 and x1 <= r[2] and r[1] <= y0 and y1 <= r[3])
            yield (x1 - x0) * (y1 - y0), depth


def union_area(rects):
    rs = _norm(rects)
    return sum(area for area, depth in _cells(rs) if depth > 0)


def overlap_area(a, b):
    ra, rb = _norm([a]), _norm([b])
    if not ra or not rb:
        return 0
    ra, rb = ra[0], rb[0]
    w = min(ra[2], rb[2]) - max(ra[0], rb[0])
    h = min(ra[3], rb[3]) - max(ra[1], rb[1])
    return w * h if w > 0 and h > 0 else 0


def max_overlap_depth(rects):
    rs = _norm(rects)
    return max((depth for _, depth in _cells(rs)), default=0)


def covered_ratio(rects, bounds):
    b = _norm([bounds])
    if not b:
        raise ValueError("bounds must have positive area")
    bx1, by1, bx2, by2 = b[0]
    clipped = []
    for x1, y1, x2, y2 in _norm(rects):
        c = (max(x1, bx1), max(y1, by1), min(x2, bx2), min(y2, by2))
        if c[0] < c[2] and c[1] < c[3]:
            clipped.append(c)
    return union_area(clipped) / ((bx2 - bx1) * (by2 - by1))
