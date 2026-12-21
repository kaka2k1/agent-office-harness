import re

_HEX = re.compile(r"^[0-9a-fA-F]+$")


def _bad(mac):
    return ValueError("invalid MAC address: %r" % (mac,))


def parse(mac):
    if not isinstance(mac, str):
        raise _bad(mac)
    s = mac.strip()
    if ":" in s or "-" in s:
        if ":" in s and "-" in s:
            raise _bad(mac)
        parts = s.split(":" if ":" in s else "-")
        if len(parts) != 6 or any(len(p) != 2 or not _HEX.match(p) for p in parts):
            raise _bad(mac)
        h = "".join(parts)
    elif "." in s:
        parts = s.split(".")
        if len(parts) != 3 or any(len(p) != 4 or not _HEX.match(p) for p in parts):
            raise _bad(mac)
        h = "".join(parts)
    else:
        h = s
        if len(h) != 12 or not _HEX.match(h):
            raise _bad(mac)
    return [int(h[i:i + 2], 16) for i in range(0, 12, 2)]


def is_valid(mac):
    try:
        parse(mac)
    except ValueError:
        return False
    return True


def format_mac(mac, style="colon", upper=False):
    octets = parse(mac)
    h = "".join("%02x" % o for o in octets)
    if style == "colon":
        out = ":".join(h[i:i + 2] for i in range(0, 12, 2))
    elif style == "dash":
        out = "-".join(h[i:i + 2] for i in range(0, 12, 2))
    elif style == "dot":
        out = ".".join(h[i:i + 4] for i in range(0, 12, 4))
    elif style == "bare":
        out = h
    else:
        raise ValueError("unknown style: %r" % (style,))
    return out.upper() if upper else out


def normalize(mac):
    return format_mac(mac)


def is_multicast(mac):
    return bool(parse(mac)[0] & 0x01)


def is_local(mac):
    return bool(parse(mac)[0] & 0x02)


def oui(mac):
    return ":".join("%02X" % o for o in parse(mac)[:3])


def mac_to_int(mac):
    n = 0
    for o in parse(mac):
        n = (n << 8) | o
    return n


def int_to_mac(n):
    if not 0 <= n < 2 ** 48:
        raise ValueError("out of range: %r" % (n,))
    return ":".join("%02x" % ((n >> shift) & 0xFF) for shift in range(40, -8, -8))


def next_mac(mac, n=1):
    return int_to_mac((mac_to_int(mac) + n) % 2 ** 48)
