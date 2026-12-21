from notify import Notifier, digest, next_allowed, replay


def test_cooldown_per_user_across_channels():
    n = Notifier(60)
    assert n.send("u", "sms", "a", 0) is True
    assert n.send("u", "email", "b", 30) is False
    assert n.send("u", "push", "c", 60) is True
    assert n.send("v", "sms", "d", 61) is True


def test_suppressed_does_not_reset_clock():
    n = Notifier(100)
    assert n.send("u", "sms", "a", 0)
    assert not n.send("u", "sms", "b", 90)
    assert n.send("u", "sms", "c", 100)
    assert [e[3] for e in n.log] == ["a", "c"]
    assert [e[3] for e in n.suppressed] == ["b"]


def test_can_send_and_next_allowed():
    n = Notifier(60)
    assert n.can_send("u", 5)
    n.send("u", "sms", "a", 10)
    assert not n.can_send("u", 69)
    assert n.can_send("u", 70)
    assert next_allowed(n, "u", 30) == 70
    assert next_allowed(n, "u", 80) == 80
    assert next_allowed(n, "other", 0) == 0


def test_stats_and_digest():
    n = Notifier(60)
    for now, u, m in [(0, "b", "m1"), (10, "b", "m2"), (20, "a", "m3"), (30, "b", "m4"), (40, "a", "m5")]:
        n.send(u, "sms", m, now)
    s = n.stats()
    assert s["sent"] == 2 and s["suppressed"] == 3
    assert s["by_user"] == {"b": 1, "a": 1}
    assert digest(n) == [{"user": "a", "count": 1, "last_message": "m5"},
                         {"user": "b", "count": 2, "last_message": "m4"}]


def test_replay():
    ev = [(0, "u", "sms", "a"), (10, "u", "sms", "b"), (70, "u", "email", "c")]
    s = replay(ev, 60)
    assert s["sent"] == 2 and s["suppressed"] == 1 and s["by_user"] == {"u": 2}
    assert replay([], 60)["sent"] == 0
