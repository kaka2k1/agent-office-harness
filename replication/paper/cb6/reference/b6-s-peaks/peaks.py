"""Peak / valley detection in a numeric series."""


def _plateau_extrema(values, sign):
    """Indices of local maxima (sign=1) or minima (sign=-1) plateaus; middle (lower) index of each."""
    n = len(values)
    out = []
    i = 1
    while i < n - 1:
        if values[i] * sign > values[i - 1] * sign:
            j = i
            while j + 1 < n and values[j + 1] == values[i]:
                j += 1
            if j + 1 < n and values[j + 1] * sign < values[i] * sign:
                out.append((i + j) // 2)
            i = j + 1
        else:
            i += 1
    return out


def _suppress(values, idxs, min_distance, sign):
    order = sorted(idxs, key=lambda i: (-values[i] * sign, i))
    kept = []
    for i in order:
        if all(abs(i - k) >= min_distance for k in kept):
            kept.append(i)
    return sorted(kept)


def _check(values, min_distance):
    if isinstance(min_distance, bool) or not isinstance(min_distance, int) or min_distance < 1:
        raise ValueError("min_distance must be an int >= 1")


def find_peaks(values, min_height=None, min_distance=1):
    _check(values, min_distance)
    idxs = _plateau_extrema(values, 1)
    if min_height is not None:
        idxs = [i for i in idxs if values[i] >= min_height]
    return _suppress(values, idxs, min_distance, 1)


def find_valleys(values, max_height=None, min_distance=1):
    _check(values, min_distance)
    idxs = _plateau_extrema(values, -1)
    if max_height is not None:
        idxs = [i for i in idxs if values[i] <= max_height]
    return _suppress(values, idxs, min_distance, -1)


def peak_report(values, **kw):
    out = []
    for i in find_peaks(values, **kw):
        out.append({"index": i, "value": values[i]})
    return out
