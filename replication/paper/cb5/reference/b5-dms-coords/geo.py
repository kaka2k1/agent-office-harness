"""Toa do GPS: do-phut-giay <-> do thap phan (thiet bi theo doi tai san)."""
import re
from decimal import Decimal, ROUND_HALF_UP

_LIMITS = {"lat": 90, "lon": 180}
_HEMI = {"N": ("lat", 1), "S": ("lat", -1), "E": ("lon", 1), "W": ("lon", -1)}


def parse_dms(s, kind=None):
    """'10°45\'30.5"N' / '10 45 30.5 N' / '-10.5' -> do thap phan (float)."""
    if kind not in (None, "lat", "lon"):
        raise ValueError("bad kind")
    text = re.sub("[°′″'\"]", " ", s)
    tokens = text.split()
    if not tokens:
        raise ValueError("empty coordinate")
    hemi = None
    if tokens[-1].upper() in _HEMI:
        hemi = tokens.pop().upper()
    if not 1 <= len(tokens) <= 3:
        raise ValueError("bad coordinate")
    try:
        nums = [float(t) for t in tokens]
    except ValueError:
        raise ValueError("bad number")
    negative = tokens[0].startswith("-")
    nums[0] = abs(nums[0])
    for i, t in enumerate(tokens):
        if i > 0 and (t.startswith("-") or t.startswith("+")):
            raise ValueError("sign only allowed on degrees")
        if i < len(tokens) - 1 and nums[i] != int(nums[i]):
            raise ValueError("only the last component may be fractional")
    if len(nums) >= 2 and nums[1] >= 60:
        raise ValueError("minutes out of range")
    if len(nums) == 3 and nums[2] >= 60:
        raise ValueError("seconds out of range")
    value = nums[0] + (nums[1] / 60 if len(nums) >= 2 else 0) + (nums[2] / 3600 if len(nums) == 3 else 0)
    if hemi is not None:
        hkind, sign = _HEMI[hemi]
        if kind is not None and hkind != kind:
            raise ValueError("hemisphere does not match kind")
        if negative and sign < 0:
            raise ValueError("both minus sign and S/W")
        if sign < 0:
            negative = True
    if negative:
        value = -value
    if kind is not None and abs(value) > _LIMITS[kind]:
        raise ValueError("out of range")
    return value


def to_dms(value, kind, precision=1):
    """Do thap phan -> 'D°MM\'SS.s"H', giay lam tron half-up, nho dung de nho phut/do."""
    if kind not in _LIMITS:
        raise ValueError("bad kind")
    if precision < 0:
        raise ValueError("precision must be >= 0")
    if abs(value) > _LIMITS[kind]:
        raise ValueError("out of range")
    if kind == "lat":
        hemi = "S" if value < 0 else "N"
    else:
        hemi = "W" if value < 0 else "E"
    scale = 10 ** precision
    units = (Decimal(repr(abs(value))) * 3600 * scale).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    units = int(units)
    secs, frac = divmod(units, scale)
    mins, sec = divmod(secs, 60)
    deg, minute = divmod(mins, 60)
    width = 2 + (precision + 1 if precision > 0 else 0)
    if precision > 0:
        sec_text = "%0*d.%0*d" % (2, sec, precision, frac)
    else:
        sec_text = "%02d" % sec
    return "%d°%02d'%s\"%s" % (deg, minute, sec_text, hemi)


def normalize_lon(x):
    """Dua kinh do ve khoang [-180, 180): 180 -> -180."""
    return (x + 180) % 360 - 180
