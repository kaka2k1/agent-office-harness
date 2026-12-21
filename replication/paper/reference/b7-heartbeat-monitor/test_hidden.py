import pytest

from heartbeat import HeartbeatMonitor


def make():
    m = HeartbeatMonitor(default_interval=10, miss_limit=3)
    m.register("a", 100)
    return m


def test_constructor_validation():
    for kw in ({"default_interval": 0}, {"default_interval": -5}, {"miss_limit": 0}, {"miss_limit": 2.5},
               {"miss_limit": -1}):
        with pytest.raises(ValueError):
            HeartbeatMonitor(**kw)
    m = HeartbeatMonitor()
    m.register("x", 0)
    assert m.deadline("x") == 90


def test_register_initial_state():
    m = make()
    assert m.last_seen("a") == 100
    assert m.beats("a") == 0
    assert m.status("a", 100) == "online"
    with pytest.raises(ValueError):
        m.register("b", 0, interval=0)
    with pytest.raises(ValueError):
        m.register("b", 0, interval=-3)


def test_unknown_device_keyerror():
    m = make()
    for call in (lambda: m.last_seen("zz"), lambda: m.beats("zz"), lambda: m.missed("zz", 5),
                 lambda: m.status("zz", 5), lambda: m.deadline("zz")):
        with pytest.raises(KeyError):
            call()


def test_missed_boundary_exactly_one_interval():
    m = make()
    assert m.missed("a", 109.9) == 0
    assert m.missed("a", 110) == 1
    assert m.missed("a", 119.99) == 1
    assert m.missed("a", 120) == 2
    assert m.missed("a", 130) == 3
    assert m.missed("a", 100) == 0
    assert m.missed("a", 50) == 0   # now before last_seen


def test_status_levels_and_offline_boundary():
    m = make()
    assert m.status("a", 105) == "online"
    assert m.status("a", 109) == "online"
    assert m.status("a", 110) == "late"
    assert m.status("a", 129) == "late"
    assert m.status("a", 130) == "offline"      # exactly miss_limit * interval of silence
    assert m.status("a", 1000) == "offline"


def test_beat_updates_and_counts():
    m = make()
    m.beat("a", 105)
    assert m.last_seen("a") == 105
    assert m.beats("a") == 1
    m.beat("a", 112)
    assert m.beats("a") == 2
    assert m.status("a", 121) == "online"
    assert m.status("a", 122) == "late"


def test_out_of_order_beat_does_not_move_last_seen_back():
    m = make()
    m.beat("a", 150)
    m.beat("a", 120)           # old packet arriving late
    assert m.last_seen("a") == 150
    assert m.beats("a") == 2   # but it is still counted
    assert m.status("a", 155) == "online"
    assert m.deadline("a") == 180
    m.beat("a", 150)
    assert m.last_seen("a") == 150


def test_beat_auto_registers_with_default_interval():
    m = HeartbeatMonitor(default_interval=20, miss_limit=2)
    m.beat("new", 500)
    assert m.last_seen("new") == 500
    assert m.beats("new") == 1
    assert m.status("new", 519) == "online"
    assert m.status("new", 520) == "late"
    assert m.status("new", 540) == "offline"


def test_register_existing_only_changes_interval():
    m = make()
    m.beat("a", 130)
    m.register("a", 999, interval=60)
    assert m.last_seen("a") == 130
    assert m.beats("a") == 1
    assert m.status("a", 189) == "online"
    assert m.status("a", 190) == "late"
    m.register("a", 5)          # None -> default interval again
    assert m.deadline("a") == 130 + 10 * 3


def test_per_device_interval_and_deadline():
    m = HeartbeatMonitor(default_interval=10, miss_limit=4)
    m.register("fast", 0, interval=2)
    m.register("slow", 0, interval=60)
    assert m.deadline("fast") == 8
    assert m.deadline("slow") == 240
    assert m.status("fast", 8) == "offline"
    assert m.status("slow", 8) == "online"
    assert m.status("slow", 60) == "late"


def test_offline_devices_sorted():
    m = HeartbeatMonitor(default_interval=10, miss_limit=2)
    for name in ("zeta", "alpha", "mid", "beta"):
        m.register(name, 0)
    m.beat("mid", 15)
    assert m.offline_devices(19) == []
    assert m.offline_devices(20) == ["alpha", "beta", "zeta"]
    assert m.offline_devices(35) == ["alpha", "beta", "mid", "zeta"]


def test_summary_always_has_three_keys():
    m = HeartbeatMonitor(default_interval=10, miss_limit=2)
    assert m.summary(0) == {"online": 0, "late": 0, "offline": 0}
    m.register("a", 0)
    m.register("b", 0)
    m.register("c", 0)
    m.beat("a", 25)
    m.beat("b", 12)
    assert m.summary(26) == {"online": 1, "late": 1, "offline": 1}
    assert m.summary(5) == {"online": 3, "late": 0, "offline": 0}
