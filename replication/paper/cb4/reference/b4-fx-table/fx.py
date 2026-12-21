"""Exchange-rate table with inverse and cross rates. Amounts are integer minor units."""
import math
from fractions import Fraction

DECIMALS = {"JPY": 0, "VND": 0, "KWD": 3}
PIVOT = "USD"


def decimals(cur):
    return DECIMALS.get(cur, 2)


def _half_away(x):
    """Round a Fraction to int, .5 goes away from zero."""
    x = Fraction(x)
    if x >= 0:
        return int(math.floor(x + Fraction(1, 2)))
    return -int(math.floor(-x + Fraction(1, 2)))


class RateTable:
    def __init__(self):
        self._rates = {}

    def set_rate(self, base, quote, rate):
        """1 unit of base = rate units of quote."""
        if base == quote:
            raise ValueError("base and quote must differ")
        if rate <= 0:
            raise ValueError("rate must be > 0")
        self._rates[(base, quote)] = Fraction(str(rate))

    def _leg(self, base, quote):
        """Direct rate, else inverse of the reverse rate, else None."""
        if (base, quote) in self._rates:
            return self._rates[(base, quote)]
        if (quote, base) in self._rates:
            return 1 / self._rates[(quote, base)]
        return None

    def get_rate(self, base, quote):
        """Exact rate as a Fraction: 1 if same currency, direct, inverse, then
        cross through USD. KeyError if no way to convert."""
        if base == quote:
            return Fraction(1)
        leg = self._leg(base, quote)
        if leg is not None:
            return leg
        a = self._leg(base, PIVOT)
        b = self._leg(PIVOT, quote)
        if a is not None and b is not None:
            return a * b
        raise KeyError((base, quote))

    def convert(self, amount_minor, base, quote):
        """Minor units of base -> minor units of quote, half away from zero."""
        rate = self.get_rate(base, quote)
        major = Fraction(amount_minor, 10 ** decimals(base))
        return _half_away(major * rate * 10 ** decimals(quote))

    def convert_table(self, amount_minor, base, quotes):
        """{quote: converted amount or None when there is no rate}, in order of quotes."""
        out = {}
        for q in quotes:
            try:
                out[q] = self.convert(amount_minor, base, q)
            except KeyError:
                out[q] = None
        return out

    def currencies(self):
        """Sorted list of every currency that appears in a rate."""
        s = set()
        for a, b in self._rates:
            s.add(a)
            s.add(b)
        return sorted(s)
