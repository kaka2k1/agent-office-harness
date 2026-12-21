"""Clock offset estimation from NTP-style request/response samples."""


def offset_delay(t0, t1, t2, t3):
    offset = ((t1 - t0) + (t2 - t3)) / 2.0
    delay = (t3 - t0) - (t2 - t1)
    return offset, delay


def is_valid(sample):
    try:
        t0, t1, t2, t3 = sample
        for v in (t0, t1, t2, t3):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                return False
    except (TypeError, ValueError):
        return False
    if t3 < t0 or t2 < t1:
        return False
    return offset_delay(t0, t1, t2, t3)[1] >= 0


def median(values):
    ordered = sorted(values)
    n = len(ordered)
    if n == 0:
        return None
    mid = n // 2
    if n % 2:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def best_offset(samples, n_best=4):
    if n_best < 1:
        raise ValueError("n_best must be >= 1")
    scored = []
    for idx, sample in enumerate(samples):
        if is_valid(sample):
            offset, delay = offset_delay(*sample)
            scored.append((delay, idx, offset))
    if not scored:
        return None
    scored.sort()
    return median([offset for _, _, offset in scored[:n_best]])


def drift_ppm(points):
    pts = list(points)
    n = len(pts)
    if n < 2:
        return None
    mean_x = sum(p[0] for p in pts) / n
    mean_y = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mean_x) ** 2 for p in pts)
    if sxx == 0:
        return None
    sxy = sum((p[0] - mean_x) * (p[1] - mean_y) for p in pts)
    return sxy / sxx * 1e6


def correct(timestamps, samples, n_best=4):
    offset = best_offset(samples, n_best)
    if offset is None:
        raise ValueError("no valid sample")
    return [ts + offset for ts in timestamps]
