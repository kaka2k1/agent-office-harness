import pytest

import approvals as m
from approvals import chain, next_approver, pending_report, route, status


def R(i, amount, dept="ops", by="zoe"):
    return {"id": i, "amount": amount, "dept": dept, "by": by}


def test_custom_levels():
    lv = [(100, "lead"), (500, "head"), (None, "board")]
    assert chain(100, levels=lv) == ["lead"]
    assert chain(101, levels=lv) == ["lead", "head"]
    assert chain(10 ** 6, levels=lv) == ["lead", "head", "board"]
    assert chain(5, levels=[(None, "solo")]) == ["solo"]
    with pytest.raises(ValueError):
        chain(501, levels=[(100, "a"), (500, "b")])
    with pytest.raises(ValueError):
        chain(1, levels=[])
    assert chain(500, levels=[(100, "a"), (500, "b")]) == ["a", "b"]


def test_dept_roles_prepended_and_deduplicated():
    dr = {"it": ["security"], "legal": ["counsel", "manager"]}
    assert chain(10, "it", dept_roles=dr) == ["security", "manager"]
    assert chain(0, "it", dept_roles=dr) == ["security", "manager"]
    assert chain(5000, "it", dept_roles=dr) == ["security", "manager", "director"]
    # 'manager' already first via dept_roles; first occurrence kept
    assert chain(5000, "legal", dept_roles=dr) == ["counsel", "manager", "director"]
    assert chain(5000, "ops", dept_roles=dr) == ["manager", "director"]
    assert chain(5000, None, dept_roles=dr) == ["manager", "director"]
    assert chain(5000, "it", dept_roles={"it": ["director"]}) == ["director", "manager"]


def test_status_uses_request_dept():
    r = R("r", 500, dept="it")
    dr = {"it": ["security"]}
    d = [("manager", "m", "approve")]
    assert status(r, d) == "approved"
    assert status(r, d, dept_roles=dr) == "pending"
    assert next_approver(r, d, dept_roles=dr) == "security"
    assert status(r, d + [("security", "s", "approve")], dept_roles=dr) == "approved"


def test_quorum_counts_distinct_users():
    r = R("r", 500)
    q = {"manager": 2}
    one = [("manager", "m1", "approve"), ("manager", "m1", "approve")]
    assert status(r, one, quorum=q) == "pending"
    assert next_approver(r, one, quorum=q) == "manager"
    two = one + [("manager", "m2", "approve")]
    assert status(r, two, quorum=q) == "approved"
    assert status(r, one, quorum={"manager": 1}) == "approved"
    assert status(r, [], quorum={"cfo": 5}) == "pending"      # quorum of roles outside the chain is irrelevant


def test_reject_beats_quorum_and_same_user_approval():
    r = R("r", 500)
    d = [("manager", "m1", "approve"), ("manager", "m2", "approve"), ("manager", "m2", "reject")]
    assert status(r, d, quorum={"manager": 2}) == "rejected"
    assert status(r, d) == "rejected"
    assert m.outstanding(r, d) == []
    assert next_approver(r, d) is None


def test_block_self_ignores_both_verdicts():
    r = R("r", 500, by="zoe")
    d = [("manager", "zoe", "approve")]
    assert status(r, d) == "approved"
    assert status(r, d, block_self=True) == "pending"
    d2 = [("manager", "zoe", "reject"), ("manager", "m1", "approve")]
    assert status(r, d2) == "rejected"
    assert status(r, d2, block_self=True) == "approved"
    assert status(R("q", 500, by="m1"), d2, block_self=True) == "rejected"


def test_outstanding_lists():
    r = R("r", 20000)
    d = [("manager", "m1", "approve"), ("director", "d1", "approve")]
    assert m.outstanding(r, d) == [("cfo", 0, 1)]
    q = {"manager": 2, "cfo": 3}
    assert m.outstanding(r, d, quorum=q) == [("manager", 1, 2), ("cfo", 0, 3)]
    assert m.outstanding(r, d + [("cfo", "c1", "approve")], quorum={"cfo": 1}) == []
    assert m.outstanding(r, [], dept_roles={"ops": ["sec"]}) == [("sec", 0, 1), ("manager", 0, 1), ("director", 0, 1), ("cfo", 0, 1)]


def test_route_with_options():
    reqs = [R("b", 500, "it"), R("a", 500, "ops"), R("c", 500, "it", by="x")]
    dec = {"b": [("manager", "m", "approve")], "c": [("security", "s", "approve")], "a": []}
    got = route(reqs, dec, dept_roles={"it": ["security"]})
    assert got == {"manager": ["a", "c"], "security": ["b"]}
    assert route(reqs, dec, quorum={"manager": 2}) == {"manager": ["a", "b", "c"]}
    assert route(reqs, {}, block_self=True, levels=[(None, "boss")]) == {"boss": ["a", "b", "c"]}


def test_pending_report_formats():
    reqs = [R("a", 500), R("b", 500, "it"), R("c", 500), R("d", 500)]
    dec = {"a": [("manager", "m1", "approve")], "c": [("manager", "m", "reject")], "d": [("manager", "m", "approve")]}
    lines = pending_report(reqs, dec, dept_roles={"it": ["security"]}, quorum={"manager": 2, "security": 1})
    assert lines == ["a: pending (next: manager 1/2)", "b: pending (next: security)", "c: rejected",
                     "d: pending (next: manager 1/2)"]
    assert pending_report(reqs, dec) == ["a: approved", "b: pending (next: manager)", "c: rejected", "d: approved"]
    assert pending_report(reqs[:1], {}, quorum={"manager": 3}) == ["a: pending (next: manager 0/3)"]
