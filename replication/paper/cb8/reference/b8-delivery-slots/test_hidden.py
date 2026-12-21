import copy

import pytest

from slots import available_slots, book, booked_units, cancel, reschedule, slot_end

SLOTS = [
    {"id": "S2", "date": "2026-03-02", "start": "10:00", "end": "12:00", "capacity": 4},
    {"id": "S1", "date": "2026-03-02", "start": "08:00", "end": "10:00", "capacity": 3},
    {"id": "S3", "date": "2026-03-03", "start": "08:00", "end": "10:00", "capacity": 2},
]
BOOK = [
    {"ref": "r1", "slot": "S1", "units": 2},
    {"ref": "r2", "slot": "S2", "units": 4},
    {"ref": "r3", "slot": "S3", "units": 1},
]
NOW = "2026-03-01 18:00"


def test_booked_units_and_skip():
    assert booked_units(BOOK, "S1") == 2
    assert booked_units(BOOK, "S1", skip_ref="r1") == 0
    assert booked_units(BOOK, "S9") == 0


def test_bad_slot_window():
    with pytest.raises(ValueError):
        slot_end({"id": "X", "date": "2026-03-02", "start": "10:00", "end": "10:00", "capacity": 1})
    with pytest.raises(ValueError):
        available_slots([{"id": "X", "date": "2026-03-02", "start": "11:00", "end": "10:00", "capacity": 1}], [], NOW, 1)


def test_available_sorted_with_free():
    got = available_slots(SLOTS, BOOK, NOW, 1)
    assert [(r["id"], r["free"]) for r in got] == [("S1", 1), ("S3", 1)]
    assert got[0] == {"id": "S1", "date": "2026-03-02", "start": "08:00", "end": "10:00", "free": 1}
    got = available_slots(SLOTS, [], NOW, 1)
    assert [r["id"] for r in got] == ["S1", "S2", "S3"]


def test_available_units_exactly_fills():
    assert [r["id"] for r in available_slots(SLOTS, BOOK, NOW, 1, units=1)] == ["S1", "S3"]
    assert [r["id"] for r in available_slots(SLOTS, BOOK, NOW, 1, units=2)] == []
    assert [r["id"] for r in available_slots(SLOTS, [], NOW, 1, units=3)] == ["S1", "S2"]
    assert [r["id"] for r in available_slots(SLOTS, [], NOW, 1, units=4)] == ["S2"]


def test_available_lead_time_inclusive_and_blackout():
    # S1 starts 2026-03-02 08:00; now 18:00 previous day = 14 h ahead
    assert "S1" in [r["id"] for r in available_slots(SLOTS, [], NOW, 14)]
    assert "S1" not in [r["id"] for r in available_slots(SLOTS, [], NOW, 15)]
    got = available_slots(SLOTS, [], NOW, 1, blackout={"2026-03-02"})
    assert [r["id"] for r in got] == ["S3"]


def test_book_returns_new_list_without_mutation():
    before = copy.deepcopy(BOOK)
    new = book(SLOTS, BOOK, "r4", "S3", 1, NOW, 2)
    assert BOOK == before
    assert new[:3] == before
    assert new[-1] == {"ref": "r4", "slot": "S3", "units": 1}
    assert len(new) == 4


def test_book_exactly_full_allowed_then_rejected():
    new = book(SLOTS, BOOK, "r4", "S1", 1, NOW, 2)
    assert booked_units(new, "S1") == 3
    with pytest.raises(ValueError):
        book(SLOTS, new, "r5", "S1", 1, NOW, 2)
    with pytest.raises(ValueError):
        book(SLOTS, BOOK, "r6", "S1", 2, NOW, 2)


def test_book_errors():
    with pytest.raises(ValueError):
        book(SLOTS, BOOK, "r1", "S3", 1, NOW, 2)      # duplicate ref
    with pytest.raises(ValueError):
        book(SLOTS, BOOK, "r9", "S3", 0, NOW, 2)
    with pytest.raises(KeyError):
        book(SLOTS, BOOK, "r9", "S9", 1, NOW, 2)
    with pytest.raises(ValueError):
        book(SLOTS, BOOK, "r9", "S3", 1, "2026-03-03 07:00", 2)   # only 1 h ahead
    assert book(SLOTS, BOOK, "r9", "S3", 1, "2026-03-03 06:00", 2)[-1]["ref"] == "r9"  # exactly 2 h


def test_cancel():
    new = cancel(BOOK, "r2")
    assert [b["ref"] for b in new] == ["r1", "r3"]
    assert len(BOOK) == 3
    with pytest.raises(KeyError):
        cancel(BOOK, "nope")


def test_reschedule_into_slot_with_room():
    new = reschedule(SLOTS, BOOK, "r3", "S1", NOW, 2)
    assert [(b["ref"], b["slot"]) for b in new] == [("r1", "S1"), ("r2", "S2"), ("r3", "S1")]
    assert BOOK[2]["slot"] == "S3"


def test_reschedule_same_slot_ignores_own_units():
    # S2 is full (4/4) because of r2 itself: moving r2 to S2 must still be valid
    new = reschedule(SLOTS, BOOK, "r2", "S2", "2026-03-02 09:30", 2)   # lead time ignored for same slot
    assert new == BOOK
    # S1 has capacity 3 with r1 (2 units): moving r1 there is fine
    assert reschedule(SLOTS, BOOK, "r1", "S1", NOW, 2) == BOOK


def test_reschedule_failures_leave_input_untouched():
    before = copy.deepcopy(BOOK)
    with pytest.raises(ValueError):
        reschedule(SLOTS, BOOK, "r2", "S1", NOW, 2)      # 4 units > 1 free
    with pytest.raises(ValueError):
        reschedule(SLOTS, BOOK, "r3", "S1", "2026-03-02 07:00", 2)   # too late for new slot
    with pytest.raises(KeyError):
        reschedule(SLOTS, BOOK, "zz", "S1", NOW, 2)
    with pytest.raises(KeyError):
        reschedule(SLOTS, BOOK, "r1", "S9", NOW, 2)
    assert BOOK == before
