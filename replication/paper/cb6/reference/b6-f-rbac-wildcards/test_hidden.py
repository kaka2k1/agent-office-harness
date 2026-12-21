import pytest

import rbac as m
from rbac import can, role_perms, roles_of, user_perms, who_can

ROLES = {
    "viewer": {"perms": ["orders:read", "items:read"]},
    "editor": {"inherits": ["viewer"], "perms": ["orders:write", "items:*"]},
    "admin": {"inherits": ["editor"], "perms": ["*"]},
    "locked": {"perms": ["-orders:delete", "-items:*"]},
    "support": {"inherits": ["locked"], "perms": ["orders:*"]},
    "auditor": {"perms": ["logs:read", "-logs:read"]},
}
USERS = {
    "ann": ["admin"],
    "bob": ["editor"],
    "cy": ["support"],
    "dee": ["admin", "locked"],
    "eve": ["auditor"],
    "zed": [],
}
UNIVERSE = ["orders:read", "orders:write", "orders:delete", "items:read", "items:create", "logs:read", "misc"]


def test_match_rules():
    assert m.match("*", "anything") and m.match("*", "a:b")
    assert m.match("orders:*", "orders:read") and m.match("orders:*", "orders:")
    assert not m.match("orders:*", "orders") and not m.match("orders:*", "ordersx:read")
    assert m.match("orders:read", "orders:read") and not m.match("orders:read", "orders:readx")
    assert not m.match("*:read", "orders:read") and m.match("*:read", "*:read")
    assert not m.match("orders:*", "items:read")


def test_wildcard_allow():
    assert can(ROLES, USERS, "ann", "anything:at_all") is True
    assert can(ROLES, USERS, "bob", "items:create") is True
    assert can(ROLES, USERS, "bob", "orders:delete") is False
    assert can(ROLES, USERS, "zed", "orders:read") is False
    assert can(ROLES, USERS, "ghost", "orders:read") is False


def test_deny_beats_allow_other_role_of_same_user():
    assert can(ROLES, USERS, "dee", "orders:delete") is False
    assert can(ROLES, USERS, "dee", "items:read") is False
    assert can(ROLES, USERS, "dee", "orders:read") is True
    assert can(ROLES, USERS, "ann", "orders:delete") is True      # deny of 'locked' does not leak to ann


def test_deny_from_parent_beats_child_allow():
    # support inherits locked (deny) and itself allows orders:*
    assert can(ROLES, USERS, "cy", "orders:delete") is False
    assert can(ROLES, USERS, "cy", "orders:write") is True
    assert can(ROLES, USERS, "cy", "items:read") is False


def test_deny_same_role_allow_and_deny_same_pattern():
    assert can(ROLES, USERS, "eve", "logs:read") is False


def test_who_can():
    assert who_can(ROLES, USERS, "orders:delete") == ["ann"]
    assert who_can(ROLES, USERS, "orders:read") == ["ann", "bob", "cy", "dee"]
    assert who_can(ROLES, USERS, "items:read") == ["ann", "bob"]
    assert who_can(ROLES, USERS, "logs:read") == ["ann", "dee"]


def test_user_perms_legacy_raw_and_universe():
    assert user_perms(ROLES, USERS, "eve") == ["-logs:read", "logs:read"]
    assert user_perms(ROLES, USERS, "bob") == sorted(["items:*", "items:read", "orders:read", "orders:write"])
    assert user_perms(ROLES, USERS, "bob", UNIVERSE) == ["items:create", "items:read", "orders:read", "orders:write"]
    assert user_perms(ROLES, USERS, "zed", UNIVERSE) == []
    assert user_perms(ROLES, USERS, "ann", ["b", "a", "b"]) == ["a", "b"]


def test_user_perms_dee_with_universe():
    assert user_perms(ROLES, USERS, "dee", UNIVERSE) == ["logs:read", "misc", "orders:read", "orders:write"]


def test_explain():
    assert m.explain(ROLES, USERS, "cy", "orders:delete") == ("denied", "locked")
    assert m.explain(ROLES, USERS, "cy", "orders:write") == ("allowed", "support")
    assert m.explain(ROLES, USERS, "dee", "items:read") == ("denied", "locked")
    assert m.explain(ROLES, USERS, "bob", "items:read") == ("allowed", "editor")
    assert m.explain(ROLES, USERS, "bob", "orders:read") == ("allowed", "viewer")
    assert m.explain(ROLES, USERS, "zed", "orders:read") == ("none", None)
    assert m.explain(ROLES, USERS, "ghost", "x") == ("none", None)
    assert m.explain(ROLES, USERS, "eve", "logs:read") == ("denied", "auditor")


def test_explain_alphabetical_tiebreak():
    roles = {"b": {"perms": ["x:*"]}, "a": {"perms": ["x:y"]}, "d": {"perms": ["-x:y"]}, "c": {"perms": ["-x:*"]}}
    users = {"u": ["b", "a"], "v": ["b", "a", "d", "c"]}
    assert m.explain(roles, users, "u", "x:y") == ("allowed", "a")
    assert m.explain(roles, users, "v", "x:y") == ("denied", "c")


def test_audit_and_errors():
    out = m.audit(ROLES, USERS, UNIVERSE)
    assert list(out) == ["ann", "bob", "cy", "dee", "eve", "zed"]
    assert out["zed"] == [] and out["eve"] == []
    assert out["ann"] == sorted(UNIVERSE)
    assert role_perms(ROLES, "locked") == {"-orders:delete", "-items:*"}
    with pytest.raises(ValueError):
        can(ROLES, {"x": ["ghost"]}, "x", "a:b")
    with pytest.raises(ValueError):
        can({"s": {"inherits": ["s"]}}, {"u": ["s"]}, "u", "a:b")
