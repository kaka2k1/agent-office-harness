"""Ma noi bo co ky tu kiem tra Luhn mod 36."""
import re

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_N = len(ALPHABET)
_CODE = re.compile(r"^([A-Z]{3})-(\d{6})-([0-9A-Z])$")


def check_char(body):
    if not isinstance(body, str) or not body:
        raise ValueError("empty body")
    factor = 2
    total = 0
    for ch in reversed(body):
        if ch not in ALPHABET:
            raise ValueError("bad character %r" % ch)
        addend = factor * ALPHABET.index(ch)
        factor = 1 if factor == 2 else 2
        total += addend // _N + addend % _N
    return ALPHABET[(_N - total % _N) % _N]


def make_code(prefix, serial):
    if not isinstance(prefix, str) or not re.fullmatch(r"[A-Z]{3}", prefix):
        raise ValueError("bad prefix")
    if isinstance(serial, bool) or not isinstance(serial, int) or not 0 <= serial <= 999999:
        raise ValueError("bad serial")
    body = "%s%06d" % (prefix, serial)
    return "%s-%06d-%s" % (prefix, serial, check_char(body))


def _norm(code):
    return code.strip().upper() if isinstance(code, str) else None


def is_valid(code):
    c = _norm(code)
    m = _CODE.match(c) if c is not None else None
    if not m:
        return False
    return check_char(m.group(1) + m.group(2)) == m.group(3)


def parse_code(code):
    if not is_valid(code):
        raise ValueError("invalid code: %r" % (code,))
    m = _CODE.match(_norm(code))
    return {"prefix": m.group(1), "serial": int(m.group(2)), "check": m.group(3)}


def next_code(code):
    p = parse_code(code)
    return make_code(p["prefix"], p["serial"] + 1)
