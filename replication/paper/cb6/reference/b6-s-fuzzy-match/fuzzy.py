"""Fuzzy matching of company / product names."""
import unicodedata


def distance(a, b):
    """Optimal string alignment distance (restricted Damerau-Levenshtein)."""
    la, lb = len(a), len(b)
    d = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        d[i][0] = i
    for j in range(lb + 1):
        d[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            v = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                v = min(v, d[i - 2][j - 2] + 1)
            d[i][j] = v
    return d[la][lb]


def normalize(s):
    s = s.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower()
    s = "".join(ch if ch.isalnum() else " " for ch in s)
    return " ".join(s.split())


def similarity(a, b):
    na, nb = normalize(a), normalize(b)
    m = max(len(na), len(nb))
    if m == 0:
        return 1.0
    return 1 - distance(na, nb) / m


def best_match(query, candidates, threshold=0.8):
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be within 0..1")
    best = None
    best_sim = -1.0
    for c in candidates:
        s = similarity(query, c)
        if s > best_sim:
            best, best_sim = c, s
    if best is None or best_sim < threshold:
        return None
    return best, best_sim


def match_all(queries, candidates, threshold=0.8):
    out = {}
    for q in queries:
        r = best_match(q, candidates, threshold)
        out[q] = r[0] if r else None
    return out
