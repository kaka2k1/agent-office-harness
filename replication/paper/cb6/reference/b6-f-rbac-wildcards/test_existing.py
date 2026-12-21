import pytest

from rbac import can, role_perms, roles_of, user_perms, who_can

ROLES = {
    "viewer": {"perms": ["orders:read", "items:read"]},
    "editor": {"inherits": ["viewer"], "perms": ["orders:write"]},
    "admin": {"inherits": ["editor"], "perms": ["orders:delete"]},
    "auditor": {"perms": ["logs:read"]},
}
USERS = {"ann": ["admin"], "bob": ["viewer", "auditor"], "cy": ["editor"], "dee": []}


def test_roles_of():
    assert roles_of(ROLES, USERS, "ann") == ["admin", "editor", "viewer"]
    assert roles_of(ROLES, USERS, "bob") == ["auditor", "viewer"]
    assert roles_of(ROLES, USERS, "nobody") == []


def test_role_perms():
    assert role_perms(ROLES, "editor") == {"orders:read", "items:read", "orders:write"}
    assert role_perms(ROLES, "auditor") == {"logs:read"}


def test_user_perms_and_can():
    assert user_perms(ROLES, USERS, "bob") == ["items:read", "logs:read", "orders:read"]
    assert can(ROLES, USERS, "ann", "orders:delete") is True
    assert can(ROLES, USERS, "cy", "orders:delete") is False
    assert can(ROLES, USERS, "nobody", "orders:read") is False
    assert user_perms(ROLES, USERS, "dee") == []


def test_who_can():
    assert who_can(ROLES, USERS, "orders:read") == ["ann", "bob", "cy"]
    assert who_can(ROLES, USERS, "logs:read") == ["bob"]


def test_errors():
    with pytest.raises(ValueError):
        roles_of(ROLES, {"x": ["ghost"]}, "x")
    cyc = {"a": {"inherits": ["b"]}, "b": {"inherits": ["a"]}}
    with pytest.raises(ValueError):
        role_perms(cyc, "a")
    with pytest.raises(ValueError):
        roles_of({"s": {"inherits": ["s"]}}, {"u": ["s"]}, "u")
