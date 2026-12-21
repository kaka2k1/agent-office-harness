"""Sap xep thu tu lay hang trong kho theo duong di hinh chu S."""
import re

_LOC = re.compile(r"^([A-Z]+)-(\d{1,3})-(\d{1,2})$")


def parse_location(loc):
    m = _LOC.match(loc.strip()) if isinstance(loc, str) else None
    if not m:
        raise ValueError("bad location: %r" % (loc,))
    return m.group(1), int(m.group(2)), int(m.group(3))


def _aisle_no(aisle):
    n = 0
    for ch in aisle:
        n = n * 26 + (ord(ch) - ord("A") + 1)
    return n


def order_picks(locations):
    parsed = [(parse_location(loc), loc.strip()) for loc in locations]
    aisles = sorted({p[0][0] for p in parsed}, key=_aisle_no)
    rank = {a: i for i, a in enumerate(aisles)}

    def key(item):
        (aisle, bay, level), _ = item
        r = rank[aisle]
        return (r, bay if r % 2 == 0 else -bay, level)

    return [text for _, text in sorted(parsed, key=key)]


def walk_distance(order):
    total = 0
    prev = None
    for loc in order:
        aisle, bay, _ = parse_location(loc)
        if prev is not None:
            total += abs(bay - prev[1]) + 3 * abs(_aisle_no(aisle) - _aisle_no(prev[0]))
        prev = (aisle, bay)
    return total


def group_by_aisle(order):
    groups = []
    for loc in order:
        aisle = parse_location(loc)[0]
        if groups and groups[-1][0] == aisle:
            groups[-1][1].append(loc.strip())
        else:
            groups.append((aisle, [loc.strip()]))
    return groups
