"""Parse NMEA 0183 RMC sentences from a GPS tracker."""


def checksum(body):
    c = 0
    for ch in body:
        c ^= ord(ch)
    return "%02X" % c


def verify(sentence):
    s = sentence.strip()
    if not s.startswith("$") or "*" not in s:
        return False
    body, _, cs = s[1:].partition("*")
    if len(cs) != 2:
        return False
    return checksum(body) == cs.upper()


def to_degrees(value, hemi):
    if not value:
        return None
    dot = value.find(".")
    if dot < 0:
        dot = len(value)
    deg = int(value[:dot - 2])
    minutes = float(value[dot - 2:])
    result = deg + minutes / 60.0
    if hemi in ("S", "W"):
        result = -result
    return round(result, 6)


def parse_rmc(sentence):
    if not verify(sentence):
        return None
    body = sentence.strip()[1:].partition("*")[0]
    f = body.split(",")
    if len(f[0]) != 5 or not f[0].isalpha() or f[0][2:] != "RMC":
        return None
    if len(f) < 10 or f[2] != "A":
        return None
    t = f[1].split(".")[0]
    if len(t) != 6 or len(f[9]) != 6:
        return None
    d = f[9]
    return {
        "time": "%s:%s:%s" % (t[0:2], t[2:4], t[4:6]),
        "date": "20%s-%s-%s" % (d[4:6], d[2:4], d[0:2]),
        "lat": to_degrees(f[3], f[4]),
        "lon": to_degrees(f[5], f[6]),
        "speed_kmh": round(float(f[7]) * 1.852, 2),
        "course": float(f[8]) if f[8] else None,
    }


def parse_many(lines):
    out = []
    for line in lines:
        r = parse_rmc(line)
        if r is not None:
            out.append(r)
    return out
