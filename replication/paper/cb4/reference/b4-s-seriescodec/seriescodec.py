"""Nen chuoi so do cam bien: run-length va delta."""


def rle_encode(values):
    runs = []
    for v in values:
        if runs and runs[-1][0] == v:
            runs[-1] = (runs[-1][0], runs[-1][1] + 1)
        else:
            runs.append((v, 1))
    return runs


def rle_decode(runs):
    out = []
    for value, count in runs:
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ValueError("invalid run count: %r" % (count,))
        out.extend([value] * count)
    return out


def delta_encode(values):
    out = []
    prev = None
    for i, v in enumerate(values):
        out.append(v if i == 0 else v - prev)
        prev = v
    return out


def delta_decode(deltas):
    out = []
    total = 0
    for d in deltas:
        total += d
        out.append(total)
    return out


def compress_series(values):
    return rle_encode(delta_encode(values))


def decompress_series(runs):
    return delta_decode(rle_decode(runs))


def compression_ratio(values):
    if not values:
        return 1.0
    return 2 * len(compress_series(values)) / len(values)
