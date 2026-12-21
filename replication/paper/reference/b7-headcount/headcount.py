"""Headcount snapshots from an HR event stream."""
import datetime

_TYPES = ("hire", "term", "transfer", "fte")
_ONE = datetime.timedelta(days=1)


def _d(s):
    return datetime.date.fromisoformat(s)


def _timeline(events):
    items = []
    for i, e in enumerate(events):
        if e["type"] not in _TYPES:
            raise ValueError("unknown event type: %r" % e["type"])
        eff = _d(e["date"])
        if e["type"] == "term":
            eff += _ONE
        items.append((eff, i, e))
    items.sort(key=lambda t: (t[0], t[1]))
    return items


def _apply(state, e):
    emp, kind = e["emp"], e["type"]
    if kind == "hire":
        if emp in state:
            raise ValueError("already active: %s" % emp)
        state[emp] = {"dept": e["dept"], "fte": e.get("fte", 1.0)}
        return True
    if emp not in state:
        return False
    if kind == "term":
        del state[emp]
    elif kind == "transfer":
        state[emp]["dept"] = e["dept"]
    else:
        state[emp]["fte"] = e["fte"]
    return True


def state_on(events, on):
    cutoff = _d(on)
    state = {}
    for eff, _, e in _timeline(events):
        if eff > cutoff:
            break
        _apply(state, e)
    return state


def headcount(events, on, dept=None):
    st = state_on(events, on)
    return sum(1 for v in st.values() if dept is None or v["dept"] == dept)


def fte_total(events, on, dept=None):
    st = state_on(events, on)
    return round(sum(v["fte"] for v in st.values() if dept is None or v["dept"] == dept), 2)


def by_dept(events, on):
    out = {}
    for v in state_on(events, on).values():
        out[v["dept"]] = out.get(v["dept"], 0) + 1
    return out


def movements(events, start, end):
    lo, hi = _d(start), _d(end)
    state = {}
    out = {"hires": 0, "terms": 0, "transfers": 0}
    for _, _, e in _timeline(events):
        if not _apply(state, e):
            continue
        if lo <= _d(e["date"]) <= hi:
            key = {"hire": "hires", "term": "terms", "transfer": "transfers"}.get(e["type"])
            if key:
                out[key] += 1
    return out


def turnover_rate(events, start, end):
    before = (_d(start) - _ONE).isoformat()
    avg = (headcount(events, before) + headcount(events, end)) / 2
    if avg == 0:
        return 0.0
    return round(movements(events, start, end)["terms"] / avg, 4)
