def unwrap(seqs, bits=16):
    if bits < 2:
        raise ValueError("bits must be >= 2")
    m = 1 << bits
    out = []
    prev = None
    for s in seqs:
        if not 0 <= s < m:
            raise ValueError("seq out of range: %r" % (s,))
        if prev is None:
            out.append(s)
        else:
            d = (s - prev) % m
            if d > m // 2:
                d -= m
            out.append(out[-1] + d)
        prev = s
    return out


def analyze(seqs, bits=16):
    ext = unwrap(seqs, bits)
    if not ext:
        return {"received": 0, "unique": 0, "duplicates": 0, "reordered": 0, "lost": 0, "loss_rate": 0.0}
    seen = set()
    high = None
    dup = late = 0
    for e in ext:
        if e in seen:
            dup += 1
            continue
        if high is not None and e < high:
            late += 1
        seen.add(e)
        high = e if high is None else max(high, e)
    span = max(ext) - min(ext) + 1
    lost = span - len(seen)
    return {"received": len(ext), "unique": len(seen), "duplicates": dup, "reordered": late,
            "lost": lost, "loss_rate": round(lost / span, 4)}


def missing(seqs, bits=16):
    ext = unwrap(seqs, bits)
    if not ext:
        return []
    m = 1 << bits
    seen = set(ext)
    return [e % m for e in range(min(ext), max(ext) + 1) if e not in seen]
