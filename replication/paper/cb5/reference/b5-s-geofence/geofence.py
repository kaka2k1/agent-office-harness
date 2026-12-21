import math

EARTH_R_KM = 6371.0088


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R_KM * math.asin(min(1.0, math.sqrt(a)))


def _clean(poly):
    pts = [tuple(p) for p in poly]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    if len(set(pts)) < 3:
        raise ValueError("polygon needs at least 3 distinct vertices")
    return pts


def _on_segment(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    if (bx - ax) * (py - ay) - (by - ay) * (px - ax) != 0:
        return False
    return min(ax, bx) <= px <= max(ax, bx) and min(ay, by) <= py <= max(ay, by)


def point_in_polygon(pt, poly):
    pts = _clean(poly)
    x, y = pt
    n = len(pts)
    for i in range(n):
        if _on_segment((x, y), pts[i], pts[(i + 1) % n]):
            return True
    inside = False
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xin:
                inside = not inside
    return inside


def polygon_area(poly):
    pts = _clean(poly)
    s = 0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def bbox(poly):
    pts = _clean(poly)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def _in_zone(pt, zone):
    t = zone.get("type")
    if t == "polygon":
        return point_in_polygon(pt, zone["points"])
    if t == "circle":
        r = zone["radius"]
        if r < 0:
            raise ValueError("negative radius")
        cx, cy = zone["center"]
        return (pt[0] - cx) ** 2 + (pt[1] - cy) ** 2 <= r * r
    raise ValueError("unknown zone type")


def classify(pt, zones):
    return [z["name"] for z in zones if _in_zone(pt, z)]


def first_entry(track, zone):
    for i, p in enumerate(track):
        if _in_zone(p, zone):
            return i
    return None


def transitions(track, zone):
    out = []
    prev = False
    for i, p in enumerate(track):
        cur = _in_zone(p, zone)
        if cur and not prev:
            out.append((i, "enter"))
        elif prev and not cur:
            out.append((i, "exit"))
        prev = cur
    return out
