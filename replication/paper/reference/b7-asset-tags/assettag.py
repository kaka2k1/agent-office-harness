"""Asset tag allocation and registry."""
import re

_SITE = re.compile(r"[A-Z]{2,3}")
_CLS = re.compile(r"[A-Z]{3}")
_TAG = re.compile(r"([A-Z]{2,3})-([A-Z]{3})-(\d{5})")
MAX_SEQ = 99999


def format_tag(site, cls, n):
    if not isinstance(site, str) or not _SITE.fullmatch(site):
        raise ValueError("bad site")
    if not isinstance(cls, str) or not _CLS.fullmatch(cls):
        raise ValueError("bad class")
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= MAX_SEQ:
        raise ValueError("bad sequence")
    return "%s-%s-%05d" % (site, cls, n)


def parse_tag(tag):
    if not isinstance(tag, str):
        raise ValueError("tag must be a string")
    m = _TAG.fullmatch(tag.strip().upper())
    if not m:
        raise ValueError("bad tag: %r" % tag)
    n = int(m.group(3))
    if n < 1:
        raise ValueError("sequence must be >= 1")
    return m.group(1), m.group(2), n


class Registry:
    def __init__(self):
        self._status = {}   # tag -> "active" | "retired"
        self._top = {}      # (site, cls) -> highest number ever allocated/registered

    def allocate(self, site, cls):
        site, cls = str(site).upper(), str(cls).upper()
        n = self._top.get((site, cls), 0) + 1
        tag = format_tag(site, cls, n)
        self._status[tag] = "active"
        self._top[(site, cls)] = n
        return tag

    def register_existing(self, tag):
        site, cls, n = parse_tag(tag)
        norm = format_tag(site, cls, n)
        if norm in self._status:
            raise ValueError("already registered: " + norm)
        self._status[norm] = "active"
        self._top[(site, cls)] = max(self._top.get((site, cls), 0), n)
        return norm

    def retire(self, tag):
        site, cls, n = parse_tag(tag)
        norm = format_tag(site, cls, n)
        if norm not in self._status:
            raise KeyError(norm)
        if self._status[norm] == "retired":
            raise ValueError("already retired")
        self._status[norm] = "retired"

    def lookup(self, tag):
        site, cls, n = parse_tag(tag)
        return self._status.get(format_tag(site, cls, n))

    def active(self, site=None, cls=None):
        site = site.upper() if site else None
        cls = cls.upper() if cls else None
        out = []
        for tag, st in self._status.items():
            if st != "active":
                continue
            s, c, _ = parse_tag(tag)
            if (site is None or s == site) and (cls is None or c == cls):
                out.append(tag)
        return sorted(out)

    def find_gaps(self, site, cls):
        site, cls = site.upper(), cls.upper()
        top = self._top.get((site, cls), 0)
        return [n for n in range(1, top + 1) if format_tag(site, cls, n) not in self._status]

    def counts(self):
        out = {}
        for tag, st in self._status.items():
            if st == "active":
                s, c, _ = parse_tag(tag)
                key = "%s-%s" % (s, c)
                out[key] = out.get(key, 0) + 1
        return out
