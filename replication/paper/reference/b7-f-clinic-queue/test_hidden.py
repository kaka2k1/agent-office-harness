import pytest

import clinicq as m


def make(limit=None, spec=()):
    q = m.ClinicQueue(limit) if limit is not None else m.ClinicQueue()
    for name, urgent, service in spec:
        q.take_ticket(name, urgent, service)
    return q


def test_old_behaviour_default_args():
    q = m.ClinicQueue()
    assert [q.take_ticket("a"), q.take_ticket("b", True), q.take_ticket("c")] == [1, 2, 3]
    assert q.waiting() == [2, 1, 3]
    assert q.call_next() == {"no": 2, "name": "b", "urgent": True, "service": "general"}
    assert q.position(3) == 2 and len(q) == 2


def test_ticket_dict_has_service_and_name_is_stripped():
    q = m.ClinicQueue()
    q.take_ticket("  Hoa ", service="vaccine")
    assert q.call_next() == {"no": 1, "name": "Hoa", "urgent": False, "service": "vaccine"}


def test_service_validation():
    q = m.ClinicQueue()
    with pytest.raises(ValueError):
        q.take_ticket("a", service="dental")
    with pytest.raises(ValueError):
        q.call_next("dental")
    with pytest.raises(ValueError):
        q.waiting("dental")
    with pytest.raises(ValueError):
        q.position(1, "dental")
    with pytest.raises(ValueError):
        m.ClinicQueue(0)
    assert q.call_next("lab") is None and len(q) == 0


def test_service_filter_for_call_waiting_position():
    q = make(spec=[("a", False, "general"), ("b", False, "vaccine"), ("c", True, "lab"),
                   ("d", True, "vaccine"), ("e", False, "vaccine")])
    assert q.waiting() == [3, 4, 1, 2, 5]
    assert q.waiting("vaccine") == [4, 2, 5]
    assert q.waiting(service="lab") == [3]
    assert q.position(2, "vaccine") == 2 and q.position(2) == 4
    assert q.position(1, "vaccine") is None and q.position(1, "general") == 1
    assert q.call_next("vaccine")["no"] == 4
    assert q.call_next("vaccine")["no"] == 2
    assert q.waiting() == [3, 1, 5]
    assert q.cancel(5) and q.call_next("vaccine") is None
    assert q.call_next(service="general")["no"] == 1


def test_streak_limit_reorders_waiting():
    q = make(2, [("u1", True, "general"), ("u2", True, "general"), ("u3", True, "general"),
                 ("n4", False, "general"), ("n5", False, "general")])
    assert q.waiting() == [1, 2, 4, 3, 5]
    assert [q.call_next()["no"] for _ in range(3)] == [1, 2, 4]
    assert q.waiting() == [3, 5]
    assert q.call_next()["no"] == 3 and q.call_next()["no"] == 5 and q.call_next() is None


def test_waiting_and_position_do_not_change_state():
    q = make(1, [("u1", True, "general"), ("u2", True, "general"), ("n3", False, "general")])
    first = q.waiting()
    assert q.waiting() == first == [1, 3, 2]
    assert q.position(3) == 2 and q.position(3) == 2
    assert q.call_next()["no"] == 1
    assert q.waiting() == [3, 2]
    assert q.waiting() == [3, 2]
    assert q.call_next()["no"] == 3


def test_streak_keeps_growing_when_no_normal_waits():
    q = make(1, [("u1", True, "general"), ("u2", True, "general"), ("u3", True, "general")])
    assert [q.call_next()["no"] for _ in range(3)] == [1, 2, 3]
    n = q.take_ticket("n4")
    u = q.take_ticket("u5", urgent=True)
    assert q.waiting() == [n, u]
    assert q.call_next()["no"] == n


def test_streak_is_shared_between_services():
    q = make(1, [("a", False, "vaccine"), ("b", True, "vaccine"), ("c", False, "general"), ("d", True, "general")])
    assert q.call_next("vaccine")["no"] == 2            # urgent, streak 1
    assert q.waiting("general") == [3, 4]               # streak >= 1 and a normal general ticket exists
    assert q.call_next("general")["no"] == 3            # normal, streak back to 0
    assert q.call_next("general")["no"] == 4
    assert q.call_next("general") is None
    assert q.call_next("vaccine")["no"] == 1


def test_streak_ignores_normal_tickets_of_other_services():
    q = make(1, [("u", True, "lab"), ("u2", True, "lab"), ("n", False, "general")])
    assert q.call_next("lab")["no"] == 1
    # no normal ticket in the lab pool, so the urgent one is still called although streak >= limit
    assert q.waiting("lab") == [2]
    assert q.call_next("lab")["no"] == 2
    assert q.call_next()["no"] == 3


def test_cancel_and_take_do_not_touch_streak():
    q = make(2, [("u1", True, "general"), ("u2", True, "general"), ("u3", True, "general"), ("n4", False, "general")])
    assert q.call_next()["no"] == 1
    assert q.cancel(2) is True
    q.take_ticket("u5", urgent=True)
    assert q.waiting() == [3, 4, 5]
    assert q.call_next()["no"] == 3     # streak was 1, now 2
    assert q.call_next()["no"] == 4     # normal forced
    assert q.call_next()["no"] == 5


def test_no_limit_means_urgent_always_first():
    q = make(None, [("n1", False, "general")] + [("u%d" % i, True, "general") for i in range(2, 7)])
    assert q.waiting() == [2, 3, 4, 5, 6, 1]
