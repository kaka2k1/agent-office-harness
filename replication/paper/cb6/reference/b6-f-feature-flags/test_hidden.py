import zlib

import pytest

import flags as m
from flags import bucket, coverage, enabled_flags, is_enabled, rollout_report


def b(key, uid):
    return zlib.crc32(("%s:%s" % (key, uid)).encode("utf-8")) % 100


def find_user(key, want_in, pct, start=0):
    """First user id whose bucket under `key` is (< pct) == want_in."""
    i = start
    while True:
        uid = "u%d" % i
        if (b(key, uid) < pct) == want_in:
            return uid
        i += 1


def test_bucket_salt_and_dict_user():
    assert bucket("f", "alice") == b("f", "alice")
    assert bucket("f", "alice", salt="s2") == b("s2", "alice")
    assert bucket("f", {"id": "alice", "groups": ["x"]}) == b("f", "alice")
    assert bucket("f", "alice", salt="") == b("", "alice")


def test_salt_changes_rollout():
    inn = find_user("f", True, 30)
    # find user in at salt "s" but out at name "f"
    uid = next("u%d" % i for i in range(5000) if b("s", "u%d" % i) < 30 and b("f", "u%d" % i) >= 30)
    flags = {"f": {"percent": 30}}
    assert is_enabled(flags, "f", inn) is True
    assert is_enabled(flags, "f", uid) is False
    flags["f"]["salt"] = "s"
    assert is_enabled(flags, "f", uid) is True
    assert m.explain(flags, "f", uid) == "rollout"


def test_explain_basic_reasons():
    flags = {"on": {"percent": 100}, "off": {"enabled": False, "percent": 100, "allow": ["a"]},
             "zero": {"percent": 0}, "allowed": {"allow": ["a"]}}
    assert m.explain(flags, "nope", "a") == "unknown"
    assert m.explain(flags, "off", "a") == "disabled"
    assert m.explain(flags, "on", "a") == "rollout"
    assert m.explain(flags, "zero", "a") == "excluded"
    assert m.explain(flags, "allowed", "a") == "allowed"
    assert is_enabled(flags, "zero", "a") is False and is_enabled(flags, "allowed", "a") is True


def test_deny_beats_allow_and_percent():
    flags = {"f": {"percent": 100, "allow": ["a", "b"], "deny": ["a"], "allow_groups": ["g"], "deny_groups": ["bad"]}}
    assert m.explain(flags, "f", "a") == "denied"
    assert m.explain(flags, "f", "b") == "allowed"
    assert m.explain(flags, "f", "c") == "rollout"
    assert m.explain(flags, "f", {"id": "c", "groups": ["g", "bad"]}) == "denied"
    assert m.explain(flags, "f", {"id": "c", "groups": ["g"]}) == "allowed"
    assert m.explain(flags, "f", {"id": "a", "groups": ["g"]}) == "denied"


def test_groups_optional():
    flags = {"f": {"percent": 0, "allow_groups": ["g"]}}
    assert m.explain(flags, "f", {"id": "x"}) == "excluded"
    assert m.explain(flags, "f", {"id": "x", "groups": None}) == "excluded"
    assert m.explain(flags, "f", {"id": "x", "groups": ["g"]}) == "allowed"
    assert m.explain(flags, "f", "x") == "excluded"


def test_requires_blocks_even_allowed_user():
    flags = {"base": {"percent": 0, "allow": ["a"]},
             "child": {"percent": 100, "allow": ["z"], "requires": "base"}}
    assert m.explain(flags, "child", "a") == "rollout"
    assert m.explain(flags, "child", "z") == "requires:base"
    assert m.explain(flags, "child", "q") == "requires:base"
    assert is_enabled(flags, "child", "z") is False
    assert m.explain({"c": {"percent": 100, "requires": "ghost"}}, "c", "a") == "requires:ghost"


def test_requires_chain_and_disabled_order():
    flags = {"a": {"percent": 100},
             "b": {"percent": 100, "requires": "a"},
             "c": {"percent": 100, "requires": "b"}}
    assert enabled_flags(flags, "u") == ["a", "b", "c"]
    flags["a"]["enabled"] = False
    assert enabled_flags(flags, "u") == []
    assert m.explain(flags, "c", "u") == "requires:b"
    assert m.explain(flags, "b", "u") == "requires:a"
    # disabled is checked before requires, so a cycle on a disabled flag is never reached
    flags2 = {"x": {"enabled": False, "requires": "x"}}
    assert m.explain(flags2, "x", "u") == "disabled"


def test_requires_cycle_raises():
    flags = {"x": {"requires": "y", "percent": 100}, "y": {"requires": "x", "percent": 100}}
    with pytest.raises(ValueError):
        m.explain(flags, "x", "u")
    with pytest.raises(ValueError):
        enabled_flags(flags, "u")
    with pytest.raises(ValueError):
        m.explain({"s": {"requires": "s", "percent": 100}}, "s", "u")
    # a cycle elsewhere does not matter if that flag is not evaluated
    flags["ok"] = {"percent": 100}
    assert m.explain(flags, "ok", "u") == "rollout"


def test_report_and_coverage_mixed_users():
    flags = {"f": {"percent": 0, "allow": ["a"], "allow_groups": ["g"], "deny": ["d"]},
             "all": {"percent": 100}}
    users = ["a", {"id": "b", "groups": ["g"]}, {"id": "c"}, "d", {"id": "d", "groups": ["g"]}]
    assert rollout_report(flags, users) == {"all": 5, "f": 2}
    assert list(rollout_report(flags, users)) == ["all", "f"]
    assert coverage(flags, "f", users) == 40
    assert coverage(flags, "all", users) == 100
    assert coverage(flags, "f", []) == 0


def test_enabled_flags_sorted_with_dict_user():
    flags = {"z": {"percent": 100}, "m": {"allow_groups": ["ops"]}, "a": {"percent": 100, "deny_groups": ["ops"]}}
    assert enabled_flags(flags, {"id": "u", "groups": ["ops"]}) == ["m", "z"]
    assert enabled_flags(flags, "u") == ["a", "z"]
