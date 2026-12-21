import pytest

import notify
from notify import Notifier, digest, next_allowed, replay

CD = {"sms": 300, "push": 0}


def test_global_mode_unchanged():
    n = Notifier(60)
    assert n.send("u", "sms", "a", 0)
    assert not n.send("u", "email", "b", 30)
    assert n.send("u", "email", "c", 60)
    assert n.can_send("u", 119, "anything") is False
    assert next_allowed(n, "u", 100) == 120


def test_channels_have_separate_clocks():
    n = Notifier(60, channel_cooldown=CD)
    assert n.send("u", "sms", "a", 0) is True
    assert n.send("u", "email", "b", 10) is True
    assert n.send("u", "sms", "c", 299) is False
    assert n.send("u", "sms", "d", 300) is True       # inclusive
    assert n.send("v", "sms", "e", 5) is True         # other user


def test_default_cooldown_for_unlisted_channel():
    n = Notifier(60, channel_cooldown=CD)
    assert n.send("u", "email", "a", 10)
    assert not n.send("u", "email", "b", 69)
    assert n.send("u", "email", "c", 70)
    m = Notifier(45, channel_cooldown={})
    assert m.send("u", "sms", "a", 0)
    assert not m.send("u", "sms", "b", 44)
    assert m.send("u", "email", "c", 44)


def test_zero_cooldown_channel_never_throttled():
    n = Notifier(60, channel_cooldown=CD)
    for i in range(4):
        assert n.send("u", "push", "p%d" % i, 7)
    assert len(n.log) == 4
    assert next_allowed(n, "u", 7, "push") == 7


def test_suppressed_does_not_move_clock():
    n = Notifier(60, channel_cooldown=CD)
    assert n.send("u", "sms", "a", 0)
    assert not n.send("u", "sms", "b", 200)
    assert n.send("u", "sms", "c", 300)               # would fail if 200 reset the clock
    assert [e[3] for e in n.log] == ["a", "c"]
    assert [e[3] for e in n.suppressed] == ["b"]


def test_channel_required_in_per_channel_mode():
    n = Notifier(60, channel_cooldown=CD)
    with pytest.raises(ValueError):
        n.can_send("u", 0)
    with pytest.raises(ValueError):
        next_allowed(n, "u", 0)
    assert n.can_send("u", 0, "sms")


def test_next_allowed_per_channel():
    n = Notifier(60, channel_cooldown=CD)
    n.send("u", "sms", "a", 100)
    n.send("u", "email", "b", 110)
    assert next_allowed(n, "u", 150, "sms") == 400
    assert next_allowed(n, "u", 150, "email") == 170
    assert next_allowed(n, "u", 500, "sms") == 500
    assert next_allowed(n, "u", 150, "push") == 150
    assert next_allowed(n, "zed", 150, "sms") == 150


def test_backwards_time_is_suppressed():
    n = Notifier(60, channel_cooldown={"sms": 10})
    assert n.send("u", "sms", "a", 100)
    assert not n.send("u", "sms", "b", 95)
    assert n.send("u", "sms", "c", 110)


def test_stats_by_channel_both_modes():
    ev = [(0, "u", "sms", "a"), (10, "u", "sms", "b"), (20, "u", "email", "c"), (30, "v", "email", "d")]
    g = replay(ev, 60)
    assert g["sent"] == 2 and g["suppressed"] == 2
    assert g["by_user"] == {"u": 1, "v": 1}
    assert g["by_channel"] == {"sms": {"sent": 1, "suppressed": 1}, "email": {"sent": 1, "suppressed": 1}}
    c = replay(ev, 60, {"sms": 300})
    assert c["sent"] == 3 and c["suppressed"] == 1
    assert c["by_user"] == {"u": 2, "v": 1}
    assert c["by_channel"] == {"sms": {"sent": 1, "suppressed": 1}, "email": {"sent": 2, "suppressed": 0}}


def test_digest_modes():
    ev = [(0, "u", "sms", "a"), (10, "u", "sms", "b"), (20, "u", "sms", "c"), (30, "u", "email", "e1"),
          (40, "u", "email", "e2"), (50, "a", "sms", "x"), (60, "a", "sms", "y")]
    n = Notifier(100)
    for now, u, ch, m in ev:
        n.send(u, ch, m, now)
    assert digest(n) == [{"user": "a", "count": 1, "last_message": "y"},
                         {"user": "u", "count": 4, "last_message": "e2"}]
    p = Notifier(100, channel_cooldown={"email": 50})
    for now, u, ch, m in ev:
        p.send(u, ch, m, now)
    assert digest(p) == [
        {"user": "a", "channel": "sms", "count": 1, "last_message": "y"},
        {"user": "u", "channel": "email", "count": 1, "last_message": "e2"},
        {"user": "u", "channel": "sms", "count": 2, "last_message": "c"},
    ]
    assert digest(Notifier(10, channel_cooldown={})) == []
    assert notify.digest(Notifier(10)) == []
