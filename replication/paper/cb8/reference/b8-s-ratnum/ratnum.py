"""Exact rational numbers."""
import math
import re


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


_INT = re.compile(r"[0-9]+\Z")
_FRAC = re.compile(r"([0-9]+)/([0-9]+)\Z")
_MIXED = re.compile(r"([0-9]+)[ ]+([0-9]+)/([0-9]+)\Z")
_DEC = re.compile(r"([0-9]+)\.([0-9]*)(?:\(([0-9]+)\))?\Z")


class Rat:
    __slots__ = ("num", "den")

    def __init__(self, num, den=1):
        if not _is_int(num) or not _is_int(den):
            raise TypeError("num and den must be ints")
        if den == 0:
            raise ZeroDivisionError("denominator is zero")
        g = math.gcd(num, den)
        if den < 0:
            g = -g
        self.num = num // g
        self.den = den // g

    @classmethod
    def parse(cls, s):
        if not isinstance(s, str):
            raise ValueError("not a string")
        t = s.strip()
        neg = False
        if t[:1] in ("+", "-"):
            neg = t[0] == "-"
            t = t[1:]
        m = _INT.match(t)
        if m:
            v = cls(int(t))
        elif _FRAC.match(t):
            a, b = _FRAC.match(t).groups()
            if int(b) == 0:
                raise ValueError("zero denominator")
            v = cls(int(a), int(b))
        elif _MIXED.match(t):
            w, a, b = _MIXED.match(t).groups()
            a, b = int(a), int(b)
            if b == 0 or a >= b:
                raise ValueError("bad mixed number")
            v = cls(int(w) * b + a, b)
        elif _DEC.match(t):
            ip, fp, rep = _DEC.match(t).groups()
            if fp == "" and rep is None:
                raise ValueError("bad decimal")
            k = len(fp)
            base = cls(int(ip + fp) if (ip + fp) else 0, 10 ** k)
            if rep is None:
                v = base
            else:
                r = len(rep)
                # 0.fp(rep): value = int(ip+fp)/10^k + int(rep)/(10^k * (10^r - 1))
                v = base + cls(int(rep), 10 ** k * (10 ** r - 1))
        else:
            raise ValueError("bad rational %r" % s)
        return -v if neg else v

    # -- helpers
    @staticmethod
    def _coerce(o):
        if isinstance(o, Rat):
            return o
        if _is_int(o):
            return Rat(o)
        return None

    def __add__(self, o):
        o = self._coerce(o)
        if o is None:
            return NotImplemented
        return Rat(self.num * o.den + o.num * self.den, self.den * o.den)

    __radd__ = __add__

    def __sub__(self, o):
        o = self._coerce(o)
        if o is None:
            return NotImplemented
        return Rat(self.num * o.den - o.num * self.den, self.den * o.den)

    def __rsub__(self, o):
        o = self._coerce(o)
        if o is None:
            return NotImplemented
        return o - self

    def __mul__(self, o):
        o = self._coerce(o)
        if o is None:
            return NotImplemented
        return Rat(self.num * o.num, self.den * o.den)

    __rmul__ = __mul__

    def __truediv__(self, o):
        o = self._coerce(o)
        if o is None:
            return NotImplemented
        if o.num == 0:
            raise ZeroDivisionError("division by zero")
        return Rat(self.num * o.den, self.den * o.num)

    def __rtruediv__(self, o):
        o = self._coerce(o)
        if o is None:
            return NotImplemented
        return o / self

    def __neg__(self):
        return Rat(-self.num, self.den)

    def __pos__(self):
        return self

    def __abs__(self):
        return Rat(abs(self.num), self.den)

    def __pow__(self, e):
        if not _is_int(e):
            return NotImplemented
        if e >= 0:
            return Rat(self.num ** e, self.den ** e)
        if self.num == 0:
            raise ZeroDivisionError("0 to a negative power")
        return Rat(self.den ** -e, self.num ** -e)

    def _cmp(self, o):
        o = self._coerce(o)
        if o is None:
            return None
        return self.num * o.den - o.num * self.den

    def __eq__(self, o):
        c = self._cmp(o)
        return NotImplemented if c is None else c == 0

    def __lt__(self, o):
        c = self._cmp(o)
        return NotImplemented if c is None else c < 0

    def __le__(self, o):
        c = self._cmp(o)
        return NotImplemented if c is None else c <= 0

    def __gt__(self, o):
        c = self._cmp(o)
        return NotImplemented if c is None else c > 0

    def __ge__(self, o):
        c = self._cmp(o)
        return NotImplemented if c is None else c >= 0

    def __hash__(self):
        if self.den == 1:
            return hash(self.num)
        return hash((self.num, self.den))

    def __bool__(self):
        return self.num != 0

    def __repr__(self):
        return "Rat(%d, %d)" % (self.num, self.den)

    def __str__(self):
        return str(self.num) if self.den == 1 else "%d/%d" % (self.num, self.den)

    def floor(self):
        return self.num // self.den

    def ceil(self):
        return -((-self.num) // self.den)

    def round(self):
        """Nearest integer, halves away from zero."""
        q, r = divmod(abs(self.num), self.den)
        if 2 * r >= self.den:
            q += 1
        return q if self.num >= 0 else -q

    def mixed(self):
        if self.den == 1:
            return str(self.num)
        w, r = divmod(abs(self.num), self.den)
        sign = "-" if self.num < 0 else ""
        if w == 0:
            return "%s%d/%d" % (sign, r, self.den)
        return "%s%d %d/%d" % (sign, w, r, self.den)

    def to_decimal(self):
        sign = "-" if self.num < 0 else ""
        n = abs(self.num)
        ip, rem = divmod(n, self.den)
        if rem == 0:
            return "%s%d" % (sign, ip)
        digits = []
        seen = {}
        while rem and rem not in seen:
            seen[rem] = len(digits)
            rem *= 10
            digits.append(str(rem // self.den))
            rem %= self.den
        if rem == 0:
            return "%s%d.%s" % (sign, ip, "".join(digits))
        i = seen[rem]
        return "%s%d.%s(%s)" % (sign, ip, "".join(digits[:i]), "".join(digits[i:]))

    def continued_fraction(self):
        out = []
        n, d = self.num, self.den
        while True:
            q = n // d
            out.append(q)
            n, d = d, n - q * d
            if d == 0:
                break
        return out
