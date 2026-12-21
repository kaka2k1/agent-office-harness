"""Doc va ghi chuoi truy van (query string) cua URL."""

_HEXDIGITS = "0123456789abcdefABCDEF"
_UNRESERVED = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")


def unquote(s):
    """Giai ma query: '+' -> dau cach, %XX -> byte (UTF-8). Chuoi % khong hop le giu nguyen."""
    s = s.replace("+", " ")
    data = s.encode("utf-8")
    out = bytearray()
    i = 0
    while i < len(data):
        c = data[i]
        if c == 0x25 and i + 2 < len(data) and chr(data[i + 1]) in _HEXDIGITS and chr(data[i + 2]) in _HEXDIGITS:
            out.append(int(data[i + 1:i + 3], 16))
            i += 3
        else:
            out.append(c)
            i += 1
    return bytes(out).decode("utf-8", "replace")


def parse(qs):
    """Tra ve dict ten -> list gia tri, theo thu tu xuat hien dau tien cua ten."""
    if qs.startswith("?"):
        qs = qs[1:]
    result = {}
    for pair in qs.split("&"):
        if not pair:
            continue
        name, _, value = pair.partition("=")
        name = unquote(name)
        if name == "":
            continue
        result.setdefault(name, []).append(unquote(value))
    return result


def get(query, name, default=None):
    """Gia tri dau tien cua ten, hoac default."""
    values = query.get(name)
    if not values:
        return default
    return values[0]


def quote(s):
    """Ma hoa phan tram (UTF-8); chi giu A-Z a-z 0-9 - . _ ~; hex viet HOA."""
    out = []
    for b in s.encode("utf-8"):
        if chr(b) in _UNRESERVED:
            out.append(chr(b))
        else:
            out.append("%%%02X" % b)
    return "".join(out)


def _text(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def build(params):
    """dict ten -> gia tri | list gia tri | None  ->  chuoi truy van (khong co '?')."""
    pairs = []
    for name, value in params.items():
        if value is None:
            continue
        values = value if isinstance(value, (list, tuple)) else [value]
        for v in values:
            pairs.append("%s=%s" % (quote(str(name)), quote(_text(v))))
    return "&".join(pairs)
