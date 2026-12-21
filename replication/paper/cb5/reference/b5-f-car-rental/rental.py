"""Car-rental quotes (money in integer cents). Times are 'YYYY-MM-DD HH:MM' strings."""
from datetime import date, datetime, timedelta

FMT = "%Y-%m-%d %H:%M"
LONG_RENTAL_DAYS = 7
LONG_RENTAL_PCT = 10


def _t(text):
    return datetime.strptime(text, FMT)


def rental_days(pickup, dropoff):
    """Number of started 24-hour blocks between pickup and dropoff (>= 1). dropoff must be after pickup."""
    seconds = (_t(dropoff) - _t(pickup)).total_seconds()
    if seconds <= 0:
        raise ValueError("dropoff must be after pickup")
    return int(-(-seconds // 86400))


def day_dates(pickup, dropoff):
    """The calendar date of the start of each 24-hour block: pickup date + 0, +1, ... (ISO strings)."""
    start = _t(pickup).date()
    return [(start + timedelta(days=i)).isoformat() for i in range(rental_days(pickup, dropoff))]


def daily_rate(car_class, rates):
    if car_class not in rates:
        raise ValueError("unknown car class %r" % (car_class,))
    return rates[car_class]


def base_price(car_class, pickup, dropoff, rates, weekend_pct=0):
    if weekend_pct < 0:
        raise ValueError("negative weekend_pct")
    rate = daily_rate(car_class, rates)
    weekend_rate = (rate * (100 + weekend_pct) + 50) // 100
    total = 0
    for d in day_dates(pickup, dropoff):
        total += weekend_rate if date.fromisoformat(d).weekday() >= 5 else rate
    return total


def extras_cost(extras, extra_rates, days):
    per_day = 0
    for name in set(extras):
        if not extra_rates or name not in extra_rates:
            raise ValueError("unknown extra %r" % (name,))
        per_day += extra_rates[name]
    return per_day * days


def long_rental_discount(base, days):
    """10% off the base price for rentals of 7+ days, rounded half up to a cent."""
    if days < LONG_RENTAL_DAYS:
        return 0
    return (base * LONG_RENTAL_PCT + 50) // 100


def quote(car_class, pickup, dropoff, rates, weekend_pct=0, extras=(), extra_rates=None):
    days = rental_days(pickup, dropoff)
    base = base_price(car_class, pickup, dropoff, rates, weekend_pct)
    discount = long_rental_discount(base, days)
    extra = extras_cost(extras, extra_rates, days)
    return {"class": car_class, "days": days, "base": base, "discount": discount, "extras": extra,
            "total": base - discount + extra}


def compare_classes(pickup, dropoff, rates, weekend_pct=0, extras=(), extra_rates=None):
    """[(class, total)] cheapest first, ties by class name."""
    rows = [(c, quote(c, pickup, dropoff, rates, weekend_pct, extras, extra_rates)["total"]) for c in rates]
    return sorted(rows, key=lambda r: (r[1], r[0]))
