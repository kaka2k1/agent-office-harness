"""GPS track utilities: distance, cleaning and segmenting of a recorded track."""
import math

EARTH_RADIUS_M = 6371000.0


def haversine_m(lat1, lon1, lat2, lon2):
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def clean_points(points):
    out = []
    for lat, lon, t in points:
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        if out and t <= out[-1][2]:
            continue
        out.append((lat, lon, t))
    return out


def split_segments(points, max_gap_s, max_jump_m):
    segments = []
    cur = []
    for p in points:
        if cur:
            prev = cur[-1]
            gap = p[2] - prev[2]
            jump = haversine_m(prev[0], prev[1], p[0], p[1])
            if gap > max_gap_s or jump > max_jump_m:
                segments.append(cur)
                cur = []
        cur.append(p)
    if cur:
        segments.append(cur)
    return segments


def _raw_distance(seg):
    total = 0.0
    for a, b in zip(seg, seg[1:]):
        total += haversine_m(a[0], a[1], b[0], b[1])
    return total


def segment_stats(seg):
    dist = _raw_distance(seg)
    dur = seg[-1][2] - seg[0][2]
    speed = dist / dur * 3.6 if dur else 0.0
    return {
        "distance_m": round(dist, 1),
        "duration_s": dur,
        "avg_speed_kmh": round(speed, 2),
    }


def summarize(points, max_gap_s, max_jump_m, min_points=2):
    cleaned = clean_points(points)
    segs = split_segments(cleaned, max_gap_s, max_jump_m)
    kept = [s for s in segs if len(s) >= min_points]
    kept_count = sum(len(s) for s in kept)
    return {
        "segments": [segment_stats(s) for s in kept],
        "total_distance_m": round(sum(_raw_distance(s) for s in kept), 1),
        "dropped_points": len(points) - kept_count,
    }
