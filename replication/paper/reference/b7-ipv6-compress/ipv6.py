"""IPv6 text helpers: expand, compress (RFC 5952), compare and classify."""
import re

_HEX = re.compile(r"[0-9A-Fa-f]{1,4}\Z")
_DEC = re.compile(r"[0-9]{1,3}\Z")


def _v4_groups(text):
    parts = text.split(".")
    if len(parts) != 4:
        raise ValueError("bad IPv4 part: %r" % text)
    nums = []
    for p in parts:
        if not _DEC.match(p) or int(p) > 255:
            raise ValueError("bad IPv4 octet: %r" % p)
        nums.append(int(p))
    return [nums[0] * 256 + nums[1], nums[2] * 256 + nums[3]]


def _groups(part, allow_v4):
    if part == "":
        return []
    items = part.split(":")
    out = []
    for i, g in enumerate(items):
        if "." in g:
            if not (allow_v4 and i == len(items) - 1):
                raise ValueError("IPv4 only allowed at the end")
            out.extend(_v4_groups(g))
        elif _HEX.match(g):
            out.append(int(g, 16))
        else:
            raise ValueError("bad group: %r" % g)
    return out


def _parse(addr):
    if not isinstance(addr, str) or addr == "":
        raise ValueError("empty address")
    if addr.count("::") > 1:
        raise ValueError("more than one '::'")
    if "::" in addr:
        head, tail = addr.split("::")
        h = _groups(head, False)
        t = _groups(tail, True)
        missing = 8 - len(h) - len(t)
        if missing < 1:
            raise ValueError("'::' must replace at least one group")
        return h + [0] * missing + t
    g = _groups(addr, True)
    if len(g) != 8:
        raise ValueError("need exactly 8 groups")
    return g


def expand(addr):
    return ":".join("%04x" % g for g in _parse(addr))


def compress(addr):
    g = _parse(addr)
    best_start, best_len = -1, 0
    i = 0
    while i < 8:
        if g[i] == 0:
            j = i
            while j < 8 and g[j] == 0:
                j += 1
            if j - i > best_len:
                best_start, best_len = i, j - i
            i = j
        else:
            i += 1
    parts = ["%x" % x for x in g]
    if best_len < 2:
        return ":".join(parts)
    left = ":".join(parts[:best_start])
    right = ":".join(parts[best_start + best_len:])
    return left + "::" + right


def is_equal(a, b):
    return _parse(a) == _parse(b)


def classify(addr):
    g = _parse(addr)
    if g == [0] * 8:
        return "unspecified"
    if g == [0] * 7 + [1]:
        return "loopback"
    first = g[0]
    if first & 0xFFC0 == 0xFE80:
        return "link-local"
    if first & 0xFE00 == 0xFC00:
        return "unique-local"
    if first >> 8 == 0xFF:
        return "multicast"
    return "other"
