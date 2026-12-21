"""Simple exponential smoothing, forecast error and seasonal indices."""


def _check_alpha(alpha):
    if not 0 < alpha <= 1:
        raise ValueError("alpha must be in (0, 1]")


def smooth(series, alpha):
    """Return (fitted, next_forecast); fitted[t] is the forecast made for period t."""
    _check_alpha(alpha)
    if not series:
        raise ValueError("empty series")
    fitted = [float(series[0])]
    for y in series[:-1]:
        fitted.append(alpha * y + (1 - alpha) * fitted[-1])
    nxt = alpha * series[-1] + (1 - alpha) * fitted[-1]
    return fitted, nxt


def mape(actual, fitted):
    if len(actual) != len(fitted):
        raise ValueError("length mismatch")
    pairs = list(zip(actual, fitted))[1:]
    errs = [abs(a - f) / abs(a) for a, f in pairs if a != 0]
    if not errs:
        return None
    return round(sum(errs) / len(errs) * 100, 4)


def best_alpha(series, candidates=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)):
    if len(series) < 2:
        raise ValueError("need at least 2 points")
    best, best_sse = None, None
    for alpha in sorted(candidates):
        fitted, _ = smooth(series, alpha)
        sse = sum((y - f) ** 2 for y, f in zip(series[1:], fitted[1:]))
        if best_sse is None or sse < best_sse - 1e-12:
            best, best_sse = alpha, sse
    return best


def seasonal_index(series, period):
    if period < 1:
        raise ValueError("period must be >= 1")
    cycles = len(series) // period
    if cycles < 1:
        raise ValueError("need at least one full cycle")
    used = series[:cycles * period]
    overall = sum(used) / len(used)
    if overall == 0:
        raise ValueError("mean is zero")
    return [round(sum(used[i::period]) / cycles / overall, 4) for i in range(period)]
