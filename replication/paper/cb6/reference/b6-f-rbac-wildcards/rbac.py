"""RBAC toi gian.

roles = {role: {"inherits": [role, ...], "perms": ["resource:action", ...]}}   (khoa thieu = rong)
users = {user: [role, ...]}
"""


def _expand(roles, role, seen):
    """Tra ve (set ten role gom ca ke thua, thu tu duyet khong quan trong)."""
    if role not in roles:
        raise ValueError("unknown role %r" % role)
    if role in seen:
        raise ValueError("inheritance cycle at %r" % role)
    out = {role}
    for parent in roles[role].get("inherits", []):
        out |= _expand(roles, parent, seen | {role})
    return out


def roles_of(roles, users, user):
    """Tat ca role cua user (ke ca ke thua), sap tang dan. User la -> []."""
    out = set()
    for r in users.get(user, []):
        out |= _expand(roles, r, frozenset())
    return sorted(out)


def role_perms(roles, role):
    """Tap quyen cua role (ke ca ke thua)."""
    perms = set()
    for r in _expand(roles, role, frozenset()):
        perms |= set(roles[r].get("perms", []))
    return perms


def match(pattern, perm):
    """'*' khop moi quyen; 'res:*' khop moi quyen bat dau bang 'res:'; con lai so sanh bang."""
    if pattern == "*":
        return True
    if pattern.endswith(":*"):
        return perm.startswith(pattern[:-1])
    return pattern == perm


def _patterns(roles, users, user):
    """Tat ca (pattern, role khai bao truc tiep) cua user, ke ca role ke thua."""
    out = []
    for r in roles_of(roles, users, user):
        for p in roles[r].get("perms", []):
            out.append((p, r))
    return out


def can(roles, users, user, perm):
    pats = _patterns(roles, users, user)
    for p, _r in pats:
        if p.startswith("-") and match(p[1:], perm):
            return False
    return any(not p.startswith("-") and match(p, perm) for p, _r in pats)


def user_perms(roles, users, user, universe=None):
    if universe is None:
        perms = set()
        for r in users.get(user, []):
            perms |= role_perms(roles, r)
        return sorted(perms)
    return sorted(p for p in set(universe) if can(roles, users, user, p))


def who_can(roles, users, perm):
    return sorted(u for u in users if can(roles, users, u, perm))


def explain(roles, users, user, perm):
    """('denied', role) | ('allowed', role) | ('none', None); role = role nho nhat theo thu tu chu cai khai bao khop."""
    pats = _patterns(roles, users, user)
    denied = sorted(r for p, r in pats if p.startswith("-") and match(p[1:], perm))
    if denied:
        return ("denied", denied[0])
    allowed = sorted(r for p, r in pats if not p.startswith("-") and match(p, perm))
    if allowed:
        return ("allowed", allowed[0])
    return ("none", None)


def audit(roles, users, universe):
    """user -> user_perms(universe), khoa sap tang dan theo ten user."""
    return {u: user_perms(roles, users, u, universe) for u in sorted(users)}
