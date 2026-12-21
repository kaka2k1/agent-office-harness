import pytest

from approvals import chain, next_approver, pending_report, route, status


def R(i, amount, dept="ops", by="zoe"):
    return {"id": i, "amount": amount, "dept": dept, "by": by}


def test_chain_boundaries():
    assert chain(0) == ["manager"]
    assert chain(1000) == ["manager"]
    assert chain(1001) == ["manager", "director"]
    assert chain(10000) == ["manager", "director"]
    assert chain(10001) == ["manager", "director", "cfo"]
    with pytest.raises(ValueError):
        chain(-1)


def test_status_and_next():
    r = R("r1", 5000)
    assert status(r, []) == "pending" and next_approver(r, []) == "manager"
    d = [("manager", "m1", "approve")]
    assert status(r, d) == "pending" and next_approver(r, d) == "director"
    d.append(("director", "d1", "approve"))
    assert status(r, d) == "approved" and next_approver(r, d) is None
    assert status(r, [("director", "d1", "reject")]) == "rejected"
    assert next_approver(r, [("director", "d1", "reject")]) is None
    assert status(r, [("cfo", "c", "reject")]) == "pending"       # cfo is not in this chain


def test_route_and_report():
    reqs = [R("b", 500), R("a", 500), R("c", 20000), R("d", 800)]
    dec = {"d": [("manager", "m", "approve")], "c": [("manager", "m", "approve"), ("director", "x", "approve")]}
    assert route(reqs, dec) == {"cfo": ["c"], "manager": ["a", "b"]}
    assert pending_report(reqs, dec) == ["b: pending (next: manager)", "a: pending (next: manager)",
                                         "c: pending (next: cfo)", "d: approved"]
    assert route([], {}) == {}
