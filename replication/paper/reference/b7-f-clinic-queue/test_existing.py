import clinicq as m


def test_numbers_and_order():
    q = m.ClinicQueue()
    assert [q.take_ticket("An"), q.take_ticket("Binh", urgent=True), q.take_ticket(" Chi "), q.take_ticket("Dung", True)] == [1, 2, 3, 4]
    assert q.waiting() == [2, 4, 1, 3]
    assert len(q) == 4
    t = q.call_next()
    assert (t["no"], t["name"], t["urgent"]) == (2, "Binh", True)
    assert q.call_next()["no"] == 4
    assert q.call_next()["name"] == "An"
    assert q.call_next()["name"] == "Chi"
    assert q.call_next() is None and len(q) == 0


def test_position_cancel():
    q = m.ClinicQueue()
    for n in ("a", "b", "c"):
        q.take_ticket(n)
    q.take_ticket("d", urgent=True)
    assert q.position(4) == 1 and q.position(1) == 2 and q.position(3) == 4 and q.position(99) is None
    assert q.cancel(1) is True and q.cancel(1) is False
    assert q.waiting() == [4, 2, 3]


def test_blank_name_rejected():
    q = m.ClinicQueue()
    for bad in ("", "   ", None):
        try:
            q.take_ticket(bad)
        except ValueError:
            continue
        raise AssertionError("expected ValueError")
