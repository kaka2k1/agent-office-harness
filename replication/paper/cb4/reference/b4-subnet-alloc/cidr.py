"""IPv4 CIDR helpers and VLSM subnet allocation (integer math only)."""

MAX_ADDR = 2 ** 32


def ip_to_int(text):
    parts = text.split(".")
    if len(parts) != 4:
        raise ValueError("bad ip %r" % text)
    value = 0
    for p in parts:
        if not (p.isascii() and p.isdigit()) or (len(p) > 1 and p[0] == "0") or int(p) > 255:
            raise ValueError("bad ip %r" % text)
        value = value * 256 + int(p)
    return value


def int_to_ip(n):
    if not 0 <= n < MAX_ADDR:
        raise ValueError("out of range")
    return ".".join(str((n >> shift) & 255) for shift in (24, 16, 8, 0))


def parse_cidr(text):
    pieces = text.split("/")
    if len(pieces) != 2 or not (pieces[1].isascii() and pieces[1].isdigit()):
        raise ValueError("bad cidr %r" % text)
    prefix = int(pieces[1])
    if prefix > 32:
        raise ValueError("bad prefix")
    net = ip_to_int(pieces[0])
    if net % (1 << (32 - prefix)):
        raise ValueError("host bits set in %r" % text)
    return net, prefix


def _fmt(net, prefix):
    return "%s/%d" % (int_to_ip(net), prefix)


def prefix_for_hosts(hosts):
    if isinstance(hosts, bool) or not isinstance(hosts, int) or hosts < 1:
        raise ValueError("hosts must be an int >= 1")
    need = hosts + 2
    size = 1
    bits = 0
    while size < need:
        size <<= 1
        bits += 1
    if bits > 32:
        raise ValueError("too many hosts")
    return 32 - bits


def usable_range(cidr):
    net, prefix = parse_cidr(cidr)
    last = net + (1 << (32 - prefix)) - 1
    if prefix >= 31:
        return int_to_ip(net), int_to_ip(last)
    return int_to_ip(net + 1), int_to_ip(last - 1)


def contains(cidr, ip):
    net, prefix = parse_cidr(cidr)
    addr = ip_to_int(ip)
    return net <= addr < net + (1 << (32 - prefix))


def overlaps(cidr_a, cidr_b):
    na, pa = parse_cidr(cidr_a)
    nb, pb = parse_cidr(cidr_b)
    return na < nb + (1 << (32 - pb)) and nb < na + (1 << (32 - pa))


def allocate(parent, requests):
    base, parent_prefix = parse_cidr(parent)
    end = base + (1 << (32 - parent_prefix))
    names = [name for name, _ in requests]
    if len(set(names)) != len(names):
        raise ValueError("duplicate names")
    items = [(prefix_for_hosts(hosts), name) for name, hosts in requests]
    items.sort()
    out = {}
    cursor = base
    for prefix, name in items:
        size = 1 << (32 - prefix)
        cursor = (cursor + size - 1) // size * size
        if cursor + size > end:
            raise ValueError("does not fit in %s" % parent)
        out[name] = _fmt(cursor, prefix)
        cursor += size
    return out


def unused_addresses(parent, allocations):
    base, parent_prefix = parse_cidr(parent)
    used = 0
    for cidr in allocations.values():
        _net, prefix = parse_cidr(cidr)
        used += 1 << (32 - prefix)
    return (1 << (32 - parent_prefix)) - used
