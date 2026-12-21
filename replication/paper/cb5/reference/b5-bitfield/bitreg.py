"""Truy cap truong bit trong thanh ghi trang thai thiet bi (IoT)."""


def mask(width):
    """Mat na gom width bit 1 (width >= 1)."""
    if width < 1:
        raise ValueError("width must be >= 1")
    return (1 << width) - 1


def extract(value, lsb, width, signed=False):
    """Lay truong width bit bat dau tu bit lsb (bit 0 la bit thap nhat)."""
    if lsb < 0:
        raise ValueError("lsb must be >= 0")
    raw = (value >> lsb) & mask(width)
    if signed and raw & (1 << (width - 1)):
        raw -= 1 << width
    return raw


def insert(value, lsb, width, field):
    """Ghi field vao truong [lsb, lsb+width) cua value, giu nguyen cac bit khac."""
    if lsb < 0:
        raise ValueError("lsb must be >= 0")
    m = mask(width)
    lo = -(1 << (width - 1))
    if field < lo or field > m:
        raise ValueError("field out of range")
    bits = field & m
    return (value & ~(m << lsb)) | (bits << lsb)


def decode(value, fields):
    """fields: list (name, lsb, width) hoac (name, lsb, width, signed)."""
    out = {}
    for f in fields:
        name, lsb, width = f[0], f[1], f[2]
        signed = bool(f[3]) if len(f) > 3 else False
        out[name] = extract(value, lsb, width, signed)
    return out


def encode(values, fields, base=0):
    """Ghep cac gia tri vao thanh ghi, bat dau tu base."""
    known = {f[0] for f in fields}
    for name in values:
        if name not in known:
            raise ValueError("unknown field: %s" % name)
    result = base
    for f in fields:
        if f[0] in values:
            result = insert(result, f[1], f[2], values[f[0]])
    return result


def set_names(value, names):
    """names: dict chi so bit -> ten co. Tra ve ten cac bit dang bat, theo thu tu bit tang dan."""
    return [names[b] for b in sorted(names) if (value >> b) & 1]


def overlaps(fields):
    """Cac cap (ten_i, ten_j), i < j theo thu tu trong fields, co khoang bit chong len nhau."""
    out = []
    for i in range(len(fields)):
        a_lo = fields[i][1]
        a_hi = a_lo + fields[i][2]
        for j in range(i + 1, len(fields)):
            b_lo = fields[j][1]
            b_hi = b_lo + fields[j][2]
            if a_lo < b_hi and b_lo < a_hi:
                out.append((fields[i][0], fields[j][0]))
    return out
