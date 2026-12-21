"""Phan tich ghi chu ban giao ca."""
import datetime
import re

STATUSES = ("OPEN", "DONE", "BLOCKED")
_ITEM = re.compile(r"^\[([A-Za-z]+)\]\s*(.*)$")
_HEADER = re.compile(r"^(SHIFT|OPERATOR)\s*:\s*(.*)$", re.IGNORECASE)


def _err(n, msg):
    return ValueError("line %d: %s" % (n, msg))


def parse_handover(text):
    shift = date = operator = None
    seen_shift = seen_operator = False
    items = []
    notes = []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = _HEADER.match(line)
        if m:
            key, value = m.group(1).upper(), m.group(2).strip()
            if key == "SHIFT":
                if seen_shift:
                    raise _err(n, "duplicate SHIFT")
                seen_shift = True
                parts = value.split()
                if len(parts) != 2:
                    raise _err(n, "SHIFT needs '<name> <YYYY-MM-DD>'")
                try:
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", parts[1]):
                        raise ValueError
                    datetime.date.fromisoformat(parts[1])
                except ValueError:
                    raise _err(n, "bad date")
                shift, date = parts[0].lower(), parts[1]
            else:
                if seen_operator:
                    raise _err(n, "duplicate OPERATOR")
                seen_operator = True
                if not value:
                    raise _err(n, "empty OPERATOR")
                operator = value
            continue
        m = _ITEM.match(line)
        if m:
            status = m.group(1).upper()
            if status not in STATUSES:
                raise _err(n, "unknown status %s" % m.group(1))
            segs = [s.strip() for s in m.group(2).split("|")]
            if not segs[0]:
                raise _err(n, "empty item text")
            fields = {}
            for seg in segs[1:]:
                if "=" not in seg:
                    raise _err(n, "field without '='")
                k, v = seg.split("=", 1)
                k = k.strip().lower()
                if not k:
                    raise _err(n, "empty field name")
                fields[k] = v.strip()
            items.append({"status": status, "text": segs[0], "fields": fields, "line": n})
            continue
        if line.startswith("- "):
            notes.append(line[2:].strip())
            continue
        raise _err(n, "unrecognised line")
    if not seen_shift:
        raise ValueError("missing SHIFT")
    return {"shift": shift, "date": date, "operator": operator, "items": items, "notes": notes}


def _prio(item):
    v = item["fields"].get("prio", "")
    return int(v) if re.fullmatch(r"\d+", v) else 9


def open_items(parsed):
    live = [i for i in parsed["items"] if i["status"] in ("OPEN", "BLOCKED")]
    return sorted(live, key=_prio)


def summarize(parsed):
    counts = {s: 0 for s in STATUSES}
    owners = set()
    for it in parsed["items"]:
        counts[it["status"]] += 1
        if it["status"] != "DONE" and it["fields"].get("owner"):
            owners.add(it["fields"]["owner"])
    counts["notes"] = len(parsed["notes"])
    counts["owners"] = sorted(owners)
    return counts
