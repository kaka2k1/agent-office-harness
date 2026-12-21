import math


def median(values):
    if not values:
        raise ValueError("empty")
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2:
        return float(s[mid])
    return (s[mid - 1] + s[mid]) / 2.0


def _sd(values):
    n = len(values)
    mean = sum(values) / n
    return math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1))


def summarize(readings):
    n = len(readings)
    mean = round(sum(readings) / n, 6) if n else None
    sd = round(_sd(readings), 6) if n >= 2 else None
    rsd = None
    if sd is not None and mean != 0:
        rsd = round(sd / abs(mean) * 100.0, 6)
    return {"n": n, "mean": mean, "sd": sd, "rsd_pct": rsd}


def reject_outliers(readings, k=3.5):
    if len(readings) < 3:
        return list(readings), []
    med = median(readings)
    mad = median([abs(x - med) for x in readings])
    if mad == 0:
        return list(readings), []
    kept, removed = [], []
    for x in readings:
        z = 0.6745 * (x - med) / mad
        (removed if abs(z) > k else kept).append(x)
    return kept, removed


def qc_flag(readings, max_rsd_pct=5.0, min_n=3):
    kept, _ = reject_outliers(readings)
    if len(kept) < min_n:
        return "insufficient"
    rsd = summarize(kept)["rsd_pct"]
    if rsd is not None and rsd > max_rsd_pct:
        return "imprecise"
    return "pass"


def blank_correct(readings, blank_readings):
    if not blank_readings:
        raise ValueError("no blank readings")
    blank = sum(blank_readings) / len(blank_readings)
    return [round(max(0.0, x - blank), 6) for x in readings]


def limit_of_detection(blank_readings, slope):
    if len(blank_readings) < 2 or slope == 0:
        raise ValueError("need >= 2 blanks and a non-zero slope")
    return round(3 * _sd(blank_readings) / abs(slope), 6)


def classify_vs_lod(values, lod):
    return ["<LOD" if v < lod else v for v in values]
