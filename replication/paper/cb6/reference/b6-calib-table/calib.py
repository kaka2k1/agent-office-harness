import bisect


def _interp(xs, ys, x, extrapolate):
    n = len(xs)
    if x <= xs[0]:
        if x == xs[0] or not extrapolate:
            return ys[0]
        i = 0
    elif x >= xs[-1]:
        if x == xs[-1] or not extrapolate:
            return ys[-1]
        i = n - 2
    else:
        i = bisect.bisect_right(xs, x) - 1
    x0, x1, y0, y1 = xs[i], xs[i + 1], ys[i], ys[i + 1]
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


class CalibTable:
    def __init__(self, points):
        merged = {}
        for raw, val in points:
            if raw in merged and merged[raw] != val:
                raise ValueError("conflicting duplicate raw %r" % (raw,))
            merged[raw] = val
        if len(merged) < 2:
            raise ValueError("need at least 2 distinct points")
        self.xs = sorted(merged)
        self.ys = [merged[x] for x in self.xs]

    def convert(self, raw, extrapolate=False):
        return round(_interp(self.xs, self.ys, raw, extrapolate), 4)

    def inverse(self, value, extrapolate=False):
        pairs = list(zip(self.ys, self.ys[1:]))
        inc = all(a < b for a, b in pairs)
        dec = all(a > b for a, b in pairs)
        if not (inc or dec):
            raise ValueError("table is not strictly monotonic")
        if inc:
            return round(_interp(self.ys, self.xs, value, extrapolate), 4)
        return round(_interp(self.ys[::-1], self.xs[::-1], value, extrapolate), 4)


def convert_series(table, raws, extrapolate=False):
    return [None if r is None else table.convert(r, extrapolate) for r in raws]
