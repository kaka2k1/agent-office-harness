import math


def _norm(points):
    return sorted({(p[0], p[1]) for p in points})


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def convex_hull(points):
    pts = _norm(points)
    if len(pts) < 3:
        return pts
    lower = []
    for p in pts:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    if len(hull) == 2 and all(_cross(pts[0], pts[-1], p) == 0 for p in pts):
        return [pts[0], pts[-1]]
    return hull


def polygon_area(vertices):
    v = [(p[0], p[1]) for p in vertices]
    if len(v) < 3:
        return 0.0
    s = 0
    for i in range(len(v)):
        x1, y1 = v[i]
        x2, y2 = v[(i + 1) % len(v)]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def hull_perimeter(points):
    h = convex_hull(points)
    if len(h) < 2:
        return 0.0
    if len(h) == 2:
        return 2 * math.hypot(h[1][0] - h[0][0], h[1][1] - h[0][1])
    total = 0.0
    for i in range(len(h)):
        a, b = h[i], h[(i + 1) % len(h)]
        total += math.hypot(b[0] - a[0], b[1] - a[1])
    return total


def is_inside_hull(points, p):
    p = (p[0], p[1])
    h = convex_hull(points)
    if not h:
        return False
    if len(h) == 1:
        return p == h[0]
    if len(h) == 2:
        a, b = h
        return _cross(a, b, p) == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) \
            and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
    for i in range(len(h)):
        if _cross(h[i], h[(i + 1) % len(h)], p) < 0:
            return False
    return True
