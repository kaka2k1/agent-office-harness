"""Scale recipes to a different number of servings with readable units."""
import re
from fractions import Fraction

_DECIMAL = re.compile(r"^\d+(\.\d+)?$")
_FRACTION = re.compile(r"^(\d+)/(\d+)$")


def _parse_plain(token):
    m = _FRACTION.match(token)
    if m:
        den = int(m.group(2))
        if den == 0:
            raise ValueError("zero denominator")
        return Fraction(int(m.group(1)), den)
    if _DECIMAL.match(token):
        return Fraction(token)
    raise ValueError("bad quantity %r" % token)


def parse_quantity(text):
    parts = text.strip().split(" ")
    if len(parts) == 1:
        return _parse_plain(parts[0])
    if len(parts) == 2 and parts[0].isascii() and parts[0].isdigit() and _FRACTION.match(parts[1]):
        return int(parts[0]) + _parse_plain(parts[1])
    raise ValueError("bad quantity %r" % text)


def format_quantity(q):
    eighths = int((Fraction(q) * 8 + Fraction(1, 2)) // 1)
    if q > 0 and eighths == 0:
        eighths = 1
    whole, rem = divmod(eighths, 8)
    frac = Fraction(rem, 8)
    if rem == 0:
        return str(whole)
    frac_text = "%d/%d" % (frac.numerator, frac.denominator)
    return frac_text if whole == 0 else "%d %s" % (whole, frac_text)


def normalize_unit(qty, unit):
    if qty == 0:
        return qty, unit
    while True:
        if unit == "tsp" and qty >= 3:
            qty, unit = qty / 3, "tbsp"
        elif unit == "tbsp" and qty >= 4:
            qty, unit = qty / 16, "cup"
        elif unit == "tbsp" and qty < 1:
            qty, unit = qty * 3, "tsp"
        elif unit == "cup" and qty < Fraction(1, 4):
            qty, unit = qty * 16, "tbsp"
        elif unit == "g" and qty >= 1000:
            qty, unit = qty / 1000, "kg"
        elif unit == "kg" and qty < 1:
            qty, unit = qty * 1000, "g"
        elif unit == "ml" and qty >= 1000:
            qty, unit = qty / 1000, "l"
        elif unit == "l" and qty < 1:
            qty, unit = qty * 1000, "ml"
        else:
            return qty, unit


def scale_ingredient(ing, factor):
    qty, unit = normalize_unit(parse_quantity(ing["qty"]) * factor, ing["unit"])
    return {"name": ing["name"], "qty": format_quantity(qty), "unit": unit}


def scale_recipe(recipe, servings_to):
    base = recipe["servings"]
    for n in (base, servings_to):
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValueError("servings must be an int >= 1")
    factor = Fraction(servings_to, base)
    return [scale_ingredient(ing, factor) for ing in recipe["ingredients"]]
