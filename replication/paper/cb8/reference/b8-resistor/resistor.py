import math

DIGITS = {"black": 0, "brown": 1, "red": 2, "orange": 3, "yellow": 4,
          "green": 5, "blue": 6, "violet": 7, "grey": 8, "white": 9}
MULT_EXP = dict(DIGITS, gold=-1, silver=-2)
TOLERANCE = {"brown": 1.0, "red": 2.0, "green": 0.5, "blue": 0.25, "violet": 0.1,
             "grey": 0.05, "gold": 5.0, "silver": 10.0}
E24 = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
       3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1]


def _norm(bands):
    return [str(b).strip().lower() for b in bands]


def decode(bands):
    b = _norm(bands)
    if len(b) not in (3, 4, 5):
        raise ValueError("need 3, 4 or 5 bands")
    ndig = 3 if len(b) == 5 else 2
    digits = b[:ndig]
    mult = b[ndig]
    tol = b[ndig + 1] if len(b) > ndig + 1 else None
    value = 0
    for c in digits:
        if c not in DIGITS:
            raise ValueError("bad digit colour %r" % c)
        value = value * 10 + DIGITS[c]
    if mult not in MULT_EXP:
        raise ValueError("bad multiplier colour %r" % mult)
    if tol is None:
        tol_pct = 20.0
    elif tol in TOLERANCE:
        tol_pct = TOLERANCE[tol]
    else:
        raise ValueError("bad tolerance colour %r" % tol)
    ohms = value * 10.0 ** MULT_EXP[mult] if MULT_EXP[mult] >= 0 else value / 10.0 ** (-MULT_EXP[mult])
    return {"ohms": ohms, "tolerance_pct": tol_pct,
            "min": ohms * (1 - tol_pct / 100.0), "max": ohms * (1 + tol_pct / 100.0)}


def format_ohms(ohms):
    for limit, suffix in ((1e9, "G"), (1e6, "M"), (1e3, "k")):
        if ohms >= limit:
            val, suf = ohms / limit, suffix
            break
    else:
        val, suf = ohms, ""
    text = ("%.3f" % val).rstrip("0").rstrip(".")
    return text + suf


def encode(ohms, tolerance_pct=5, bands=4):
    if bands not in (4, 5):
        raise ValueError("bands must be 4 or 5")
    if ohms <= 0:
        raise ValueError("ohms must be > 0")
    tol_name = None
    for name, pct in TOLERANCE.items():
        if pct == tolerance_pct:
            tol_name = name
    if tol_name is None:
        raise ValueError("unsupported tolerance")
    ndig = bands - 2
    names = {v: k for k, v in DIGITS.items()}
    mult_names = {v: k for k, v in MULT_EXP.items()}
    for exp in range(-2, 10):
        scaled = round(ohms / 10.0 ** exp, 6)
        if scaled == int(scaled) and 10 ** (ndig - 1) <= scaled < 10 ** ndig:
            digs = str(int(scaled))
            return [names[int(c)] for c in digs] + [mult_names[exp], tol_name]
    raise ValueError("value not representable: %r" % ohms)


def nearest_e24(ohms):
    if ohms <= 0:
        raise ValueError("ohms must be > 0")
    k = math.floor(math.log10(ohms))
    best = None
    for dec in (k - 1, k, k + 1):
        for e in E24:
            cand = e * 10.0 ** dec
            dist = abs(math.log(cand / ohms))
            if best is None or dist < best[0] - 1e-12:
                best = (dist, cand)
    return round(best[1], 6)
