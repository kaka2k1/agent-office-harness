"""Dat khung gio giao hang (delivery slots) cho khach online."""
from datetime import datetime, timedelta


def _dt(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


def slot_start(slot):
    return _dt(slot["date"] + " " + slot["start"])


def slot_end(slot):
    end = _dt(slot["date"] + " " + slot["end"])
    if end <= slot_start(slot):
        raise ValueError("slot end must be after start")
    return end


def booked_units(bookings, slot_id, skip_ref=None):
    return sum(b["units"] for b in bookings if b["slot"] == slot_id and b["ref"] != skip_ref)


def _find_slot(slots, slot_id):
    for s in slots:
        if s["id"] == slot_id:
            return s
    raise KeyError(slot_id)


def _lead_ok(slot, now, lead_hours):
    return slot_start(slot) - _dt(now) >= timedelta(hours=lead_hours)


def available_slots(slots, bookings, now, lead_hours, units=1, blackout=()):
    """Cac khung con cho cho `units` don vi, du thoi gian chuan bi, khong thuoc ngay blackout."""
    out = []
    for s in slots:
        slot_end(s)
        if s["date"] in blackout:
            continue
        if not _lead_ok(s, now, lead_hours):
            continue
        free = s["capacity"] - booked_units(bookings, s["id"])
        if free < units:
            continue
        out.append({"id": s["id"], "date": s["date"], "start": s["start"], "end": s["end"], "free": free})
    out.sort(key=lambda r: (r["date"], r["start"], r["id"]))
    return out


def book(slots, bookings, ref, slot_id, units, now, lead_hours):
    """Tra ve danh sach bookings MOI (khong sua danh sach cu)."""
    if units < 1:
        raise ValueError("units must be >= 1")
    if any(b["ref"] == ref for b in bookings):
        raise ValueError("duplicate ref")
    slot = _find_slot(slots, slot_id)
    if not _lead_ok(slot, now, lead_hours):
        raise ValueError("too late")
    if slot["capacity"] - booked_units(bookings, slot_id) < units:
        raise ValueError("slot full")
    return list(bookings) + [{"ref": ref, "slot": slot_id, "units": units}]


def cancel(bookings, ref):
    if not any(b["ref"] == ref for b in bookings):
        raise KeyError(ref)
    return [b for b in bookings if b["ref"] != ref]


def reschedule(slots, bookings, ref, new_slot_id, now, lead_hours):
    """Doi khung gio; booking cua chinh no khong tinh vao suc chua khung moi."""
    current = next((b for b in bookings if b["ref"] == ref), None)
    if current is None:
        raise KeyError(ref)
    slot = _find_slot(slots, new_slot_id)
    if new_slot_id != current["slot"] and not _lead_ok(slot, now, lead_hours):
        raise ValueError("too late")
    if slot["capacity"] - booked_units(bookings, new_slot_id, skip_ref=ref) < current["units"]:
        raise ValueError("slot full")
    return [dict(b, slot=new_slot_id) if b["ref"] == ref else dict(b) for b in bookings]
