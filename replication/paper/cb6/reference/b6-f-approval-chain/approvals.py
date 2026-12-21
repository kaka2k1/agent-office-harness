"""Chuoi duyet yeu cau chi theo so tien.

request = {"id": str, "amount": int, "dept": str, "by": str (nguoi de nghi)}
decisions = list (role, user, verdict), verdict = "approve" | "reject", theo thu tu xay ra.
"""

LEVELS = [(1000, "manager"), (10000, "director"), (None, "cfo")]


def chain(amount, dept=None, levels=LEVELS, dept_roles=None):
    """Cac role phai duyet, theo thu tu: role rieng cua dept (neu co) roi tu cap thap nhat toi cap dau tien bao phu amount."""
    if amount < 0:
        raise ValueError("negative amount")
    roles = []
    covered = False
    for limit, role in levels:
        roles.append(role)
        if limit is None or amount <= limit:
            covered = True
            break
    if not covered:
        raise ValueError("amount %r exceeds every level" % (amount,))
    extra = list((dept_roles or {}).get(dept, []))
    out = []
    for r in extra + roles:
        if r not in out:
            out.append(r)
    return out


def _state(request, decisions, levels, dept_roles, quorum, block_self):
    """(da_tu_choi, list (role, so_nguoi_duyet, can)) theo thu tu chain."""
    roles = chain(request["amount"], request.get("dept"), levels, dept_roles)
    rejected = False
    approvers = {r: set() for r in roles}
    for role, user, verdict in decisions:
        if role not in approvers:
            continue
        if block_self and user == request["by"]:
            continue
        if verdict == "reject":
            rejected = True
        elif verdict == "approve":
            approvers[role].add(user)
    need = quorum or {}
    return rejected, [(r, len(approvers[r]), need.get(r, 1)) for r in roles]


def outstanding(request, decisions, levels=LEVELS, dept_roles=None, quorum=None, block_self=False):
    """List (role, da_co, can) cac role chua du so nguoi duyet, theo thu tu chain (rong neu da approved/rejected)."""
    rejected, states = _state(request, decisions, levels, dept_roles, quorum, block_self)
    if rejected:
        return []
    return [(r, have, need) for r, have, need in states if have < need]


def status(request, decisions, levels=LEVELS, dept_roles=None, quorum=None, block_self=False):
    rejected, states = _state(request, decisions, levels, dept_roles, quorum, block_self)
    if rejected:
        return "rejected"
    if all(have >= need for _r, have, need in states):
        return "approved"
    return "pending"


def next_approver(request, decisions, levels=LEVELS, dept_roles=None, quorum=None, block_self=False):
    """Role dau tien trong chain chua du nguoi duyet; None neu da approved/rejected."""
    out = outstanding(request, decisions, levels, dept_roles, quorum, block_self)
    return out[0][0] if out else None


def route(requests, decisions_by_id, levels=LEVELS, dept_roles=None, quorum=None, block_self=False):
    """role -> list id (sap tang dan) cac yeu cau dang cho role do duyet; khoa sap tang dan."""
    out = {}
    for req in requests:
        role = next_approver(req, decisions_by_id.get(req["id"], []), levels, dept_roles, quorum, block_self)
        if role is not None:
            out.setdefault(role, []).append(req["id"])
    return {r: sorted(out[r]) for r in sorted(out)}


def pending_report(requests, decisions_by_id, levels=LEVELS, dept_roles=None, quorum=None, block_self=False):
    """Moi yeu cau mot dong: '<id>: approved' | '<id>: rejected' | '<id>: pending (next: <role>)'
    (them ' <co>/<can>' sau role khi can > 1)."""
    lines = []
    for req in requests:
        decisions = decisions_by_id.get(req["id"], [])
        st = status(req, decisions, levels, dept_roles, quorum, block_self)
        if st == "pending":
            role, have, need = outstanding(req, decisions, levels, dept_roles, quorum, block_self)[0]
            tail = role if need == 1 else "%s %d/%d" % (role, have, need)
            lines.append("%s: pending (next: %s)" % (req["id"], tail))
        else:
            lines.append("%s: %s" % (req["id"], st))
    return lines
