def fit(xs, ys):
    n = len(xs)
    if n != len(ys) or n < 2:
        raise ValueError("need >= 2 matching points")
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        raise ValueError("all x equal")
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    ss_res = sum((y - (slope * x + intercept)) ** 2 for x, y in zip(xs, ys))
    ss_tot = sum((y - my) ** 2 for y in ys)
    r2 = 1.0 if ss_tot == 0 else 1.0 - ss_res / ss_tot
    return {"slope": slope, "intercept": intercept, "r2": r2}


def residuals(xs, ys, f):
    return [y - (f["slope"] * x + f["intercept"]) for x, y in zip(xs, ys)]


def predict_conc(f, signal, xs):
    if f["slope"] == 0:
        raise ValueError("flat curve")
    conc = round((signal - f["intercept"]) / f["slope"], 6)
    if conc < min(xs):
        status = "below"
    elif conc > max(xs):
        status = "above"
    else:
        status = "in range"
    return {"conc": conc, "status": status}


def refit(xs, ys, min_r2=0.99, min_points=4):
    idx = list(range(len(xs)))
    dropped = []
    while True:
        cx = [xs[i] for i in idx]
        cy = [ys[i] for i in idx]
        f = fit(cx, cy)
        if f["r2"] >= min_r2 or len(idx) <= min_points:
            break
        res = residuals(cx, cy, f)
        worst = max(range(len(res)), key=lambda j: (abs(res[j]), -j))
        dropped.append(idx.pop(worst))
    out = dict(f)
    out["dropped"] = dropped
    return out


def lod_loq(sd_blank, slope):
    if sd_blank < 0 or slope == 0:
        raise ValueError("invalid input")
    return round(3.3 * sd_blank / abs(slope), 6), round(10 * sd_blank / abs(slope), 6)
