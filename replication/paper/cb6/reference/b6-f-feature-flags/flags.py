"""Feature flag don gian voi rollout theo phan tram.

flags = {ten: {"enabled": bool (mac dinh True), "percent": int 0..100 (mac dinh 0), "allow": [user, ...] (mac dinh []),
               "deny": [...], "allow_groups": [...], "deny_groups": [...], "salt": str, "requires": ten flag}}
user = chuoi id hoac dict {"id": str, "groups": [str, ...]}
"""
import zlib


def _uid(user):
    return user["id"] if isinstance(user, dict) else user


def _groups(user):
    if isinstance(user, dict):
        return set(user.get("groups") or [])
    return set()


def bucket(flag_name, user, salt=None):
    """Xo user vao thung 0..99 mot cach on dinh."""
    key = salt if salt is not None else flag_name
    return zlib.crc32(("%s:%s" % (key, _uid(user))).encode("utf-8")) % 100


def _explain(flags, name, user, chain):
    flag = flags.get(name)
    if flag is None:
        return "unknown"
    if not flag.get("enabled", True):
        return "disabled"
    req = flag.get("requires")
    if req is not None:
        if name in chain or req in chain or req == name:
            raise ValueError("requires cycle at %r" % name)
        sub = _explain(flags, req, user, chain + (name,))
        if sub not in ("allowed", "rollout"):
            return "requires:%s" % req
    uid, groups = _uid(user), _groups(user)
    if uid in flag.get("deny", []) or groups & set(flag.get("deny_groups", [])):
        return "denied"
    if uid in flag.get("allow", []) or groups & set(flag.get("allow_groups", [])):
        return "allowed"
    if bucket(name, user, flag.get("salt")) < flag.get("percent", 0):
        return "rollout"
    return "excluded"


def explain(flags, name, user):
    return _explain(flags, name, user, ())


def is_enabled(flags, name, user):
    return explain(flags, name, user) in ("allowed", "rollout")


def enabled_flags(flags, user):
    """Danh sach ten flag bat cho user, sap tang dan."""
    return sorted(n for n in flags if is_enabled(flags, n, user))


def rollout_report(flags, users):
    """ten flag -> so phan tu cua users duoc bat (khoa sap tang dan)."""
    return {n: sum(1 for u in users if is_enabled(flags, n, u)) for n in sorted(flags)}


def coverage(flags, name, users):
    """Ti le phan tram (so nguyen, lam tron xuong) users duoc bat; users rong -> 0."""
    if not users:
        return 0
    return 100 * sum(1 for u in users if is_enabled(flags, name, u)) // len(users)


def describe(flags, name):
    """Mot dong mo ta flag: '<ten>: unknown' | '<ten>: off' | '<ten>: <percent>%'."""
    flag = flags.get(name)
    if flag is None:
        return "%s: unknown" % name
    if not flag.get("enabled", True):
        return "%s: off" % name
    return "%s: %d%%" % (name, flag.get("percent", 0))
