"""Statistics over web-server access logs (common log format)."""
import re

LINE_RE = re.compile(
    r'^(\S+) \S+ \S+ \[[^\]]*\] "(\S+) (\S+)(?: [^"]*)?" (\d{3}) (\d+|-)$'
)
CLASSES = ("1xx", "2xx", "3xx", "4xx", "5xx")


def parse_line(line):
    m = LINE_RE.match(line.strip())
    if not m:
        return None
    ip, method, url, status, size = m.groups()
    status = int(status)
    if not 100 <= status <= 599:
        return None
    return {
        "ip": ip,
        "method": method,
        "path": url.split("?", 1)[0],
        "status": status,
        "size": 0 if size == "-" else int(size),
    }


def _records(lines):
    """Yield parsed records, with None for malformed lines; blank lines are skipped."""
    for line in lines:
        if not line.strip():
            continue
        yield parse_line(line)


def _cls(status):
    return "%dxx" % (status // 100)


def status_histogram(lines):
    hist = {c: 0 for c in CLASSES}
    hist["malformed"] = 0
    for rec in _records(lines):
        if rec is None:
            hist["malformed"] += 1
        else:
            hist[_cls(rec["status"])] += 1
    return hist


def code_histogram(lines):
    counts = {}
    for rec in _records(lines):
        if rec is not None:
            counts[rec["status"]] = counts.get(rec["status"], 0) + 1
    return dict(sorted(counts.items()))


def error_rate(lines):
    total = errors = 0
    for rec in _records(lines):
        if rec is None:
            continue
        total += 1
        if rec["status"] >= 400:
            errors += 1
    return round(errors / total, 4) if total else 0.0


def top_error_paths(lines, n=3):
    counts = {}
    for rec in _records(lines):
        if rec is not None and rec["status"] >= 400:
            counts[rec["path"]] = counts.get(rec["path"], 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return ranked[:max(n, 0)]


def bytes_by_class(lines):
    totals = {c: 0 for c in CLASSES}
    for rec in _records(lines):
        if rec is not None:
            totals[_cls(rec["status"])] += rec["size"]
    return totals
