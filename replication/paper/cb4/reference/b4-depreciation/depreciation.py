"""Asset depreciation schedules. Money in integer cents, life in whole years."""
import math
from fractions import Fraction


def _half_up(x):
    return int(math.floor(Fraction(x) + Fraction(1, 2)))


def _check(cost, salvage, life):
    if life < 1 or salvage < 0 or cost < salvage:
        raise ValueError("invalid asset parameters")


def straight_line(cost, salvage, life):
    """Yearly depreciation; the leftover cents go one each to the EARLIEST years."""
    _check(cost, salvage, life)
    base, extra = divmod(cost - salvage, life)
    return [base + (1 if i < extra else 0) for i in range(life)]


def sum_of_years(cost, salvage, life):
    """Sum-of-years-digits; every year rounded half up, last year absorbs the
    rounding difference so the total is exactly cost - salvage."""
    _check(cost, salvage, life)
    depreciable = cost - salvage
    digits = life * (life + 1) // 2
    out = []
    for i in range(life - 1):
        out.append(_half_up(Fraction(depreciable * (life - i), digits)))
    out.append(depreciable - sum(out))
    return out


def declining_balance(cost, salvage, life, factor=2):
    """Declining balance with automatic switch to straight line.

    Each year: db = book * factor / life (half up); sl = (book - salvage) /
    years still remaining including this one (half up); depreciation is the
    larger of the two, but never more than book - salvage.
    """
    _check(cost, salvage, life)
    f = Fraction(str(factor))
    book = cost
    out = []
    for i in range(life):
        remaining = life - i
        db = _half_up(book * f / life)
        sl = _half_up(Fraction(book - salvage, remaining))
        dep = min(max(db, sl), book - salvage)
        out.append(dep)
        book -= dep
    return out


METHODS = {"sl": straight_line, "syd": sum_of_years, "db": declining_balance}


def schedule(cost, salvage, life, method="sl"):
    """Rows {year, depreciation, accumulated, book_value} for years 1..life."""
    if method not in METHODS:
        raise ValueError("unknown method %r" % (method,))
    deps = METHODS[method](cost, salvage, life)
    rows = []
    acc = 0
    for i, d in enumerate(deps, 1):
        acc += d
        rows.append({"year": i, "depreciation": d, "accumulated": acc,
                     "book_value": cost - acc})
    return rows


def book_value_at(cost, salvage, life, method, year):
    """Book value after `year` full years (0 -> cost, >= life -> salvage)."""
    if year < 0:
        raise ValueError("negative year")
    if year == 0:
        _check(cost, salvage, life)
        return cost
    rows = schedule(cost, salvage, life, method)
    if year >= life:
        return rows[-1]["book_value"]
    return rows[year - 1]["book_value"]
