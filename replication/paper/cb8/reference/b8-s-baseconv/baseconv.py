"""Positional numeral systems: plain bases, negabinary, balanced ternary, bijective."""
import string

_DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"


def _int(n, name="n"):
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("%s must be an int" % name)


def _base(b):
    _int(b, "base")
    if not 2 <= b <= 36:
        raise ValueError("base must be in 2..36")


def to_base(n, base, upper=False):
    _int(n)
    _base(base)
    if n == 0:
        return "0"
    sign = "-" if n < 0 else ""
    n = abs(n)
    out = []
    while n:
        n, r = divmod(n, base)
        out.append(_DIGITS[r])
    s = "".join(reversed(out))
    return sign + (s.upper() if upper else s)


def from_base(s, base):
    _base(base)
    if not isinstance(s, str):
        raise ValueError("s must be a str")
    t = s
    neg = False
    if t[:1] in ("+", "-"):
        neg = t[0] == "-"
        t = t[1:]
    if not t:
        raise ValueError("no digits")
    v = 0
    for ch in t:
        d = _DIGITS.find(ch.lower()) if ch.isascii() else -1
        if d < 0 or d >= base:
            raise ValueError("bad digit %r" % ch)
        v = v * base + d
    return -v if neg else v


def convert(s, from_b, to_b, upper=False):
    return to_base(from_base(s, from_b), to_b, upper)


def to_negabinary(n):
    _int(n)
    if n == 0:
        return "0"
    out = []
    while n:
        r = n & 1
        out.append(str(r))
        n = (n - r) // -2
    return "".join(reversed(out))


def from_negabinary(s):
    if not isinstance(s, str) or not s or any(c not in "01" for c in s):
        raise ValueError("bad negabinary")
    v = 0
    for c in s:
        v = v * -2 + int(c)
    return v


def to_balanced_ternary(n):
    _int(n)
    if n == 0:
        return "0"
    out = []
    while n:
        r = n % 3
        if r == 2:
            out.append("-")
            n = (n + 1) // 3
        else:
            out.append("0" if r == 0 else "+")
            n //= 3
    return "".join(reversed(out))


def from_balanced_ternary(s):
    if not isinstance(s, str) or not s or any(c not in "-0+" for c in s):
        raise ValueError("bad balanced ternary")
    v = 0
    for c in s:
        v = v * 3 + {"-": -1, "0": 0, "+": 1}[c]
    return v


def _alpha(alphabet):
    if not isinstance(alphabet, str) or not alphabet or len(set(alphabet)) != len(alphabet):
        raise ValueError("bad alphabet")


def to_bijective(n, alphabet=string.ascii_uppercase):
    _int(n)
    _alpha(alphabet)
    if n < 1:
        raise ValueError("n must be >= 1")
    b = len(alphabet)
    out = []
    while n > 0:
        n -= 1
        n, r = divmod(n, b)
        out.append(alphabet[r])
    return "".join(reversed(out))


def from_bijective(s, alphabet=string.ascii_uppercase):
    _alpha(alphabet)
    if not isinstance(s, str) or not s:
        raise ValueError("empty")
    b = len(alphabet)
    v = 0
    for c in s:
        i = alphabet.find(c)
        if i < 0:
            raise ValueError("bad char %r" % c)
        v = v * b + i + 1
    return v
