from flags import bucket, coverage, describe, enabled_flags, is_enabled, rollout_report

FLAGS = {
    "beta-ui": {"percent": 100},
    "dark": {"percent": 0, "allow": ["vip"]},
    "off": {"enabled": False, "percent": 100, "allow": ["vip"]},
    "half": {"percent": 50},
}


def test_bucket_stable_and_in_range():
    assert bucket("half", "u1") == bucket("half", "u1")
    assert all(0 <= bucket("f", "user%d" % i) < 100 for i in range(200))



def test_is_enabled_basic():
    assert is_enabled(FLAGS, "beta-ui", "anyone") is True
    assert is_enabled(FLAGS, "dark", "vip") is True
    assert is_enabled(FLAGS, "dark", "other") is False
    assert is_enabled(FLAGS, "off", "vip") is False
    assert is_enabled(FLAGS, "missing", "vip") is False


def test_half_matches_bucket():
    for i in range(50):
        u = "user%d" % i
        assert is_enabled(FLAGS, "half", u) == (bucket("half", u) < 50)


def test_lists():
    got = enabled_flags(FLAGS, "vip")
    assert got == sorted(got) and "beta-ui" in got and "dark" in got and "off" not in got
    assert enabled_flags({}, "x") == []
    users = ["vip", "a", "b", "c"]
    r = rollout_report(FLAGS, users)
    assert list(r) == ["beta-ui", "dark", "half", "off"]
    assert r["beta-ui"] == 4 and r["off"] == 0 and r["dark"] == 1


def test_coverage():
    assert coverage(FLAGS, "beta-ui", ["a", "b", "c"]) == 100
    assert coverage(FLAGS, "dark", ["vip", "a", "b"]) == 33
    assert coverage(FLAGS, "dark", []) == 0


def test_describe():
    assert describe(FLAGS, "half") == "half: 50%"
    assert describe(FLAGS, "off") == "off: off"
    assert describe(FLAGS, "nope") == "nope: unknown"
    assert describe({"x": {}}, "x") == "x: 0%"
