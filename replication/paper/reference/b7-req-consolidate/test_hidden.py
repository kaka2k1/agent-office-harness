import pytest

from reqpo import consolidate


def rq(i, dept, vendor, sku, qty, price, need="2025-03-10"):
    return {"id": i, "dept": dept, "vendor": vendor, "sku": sku, "qty": qty, "unit_price": price, "need_by": need}


def test_empty():
    assert consolidate([]) == ([], [])
    assert consolidate([], min_po=100, approval_limit=10) == ([], [])


def test_merge_same_sku_and_price():
    reqs = [
        rq("R1", "ops", "acme", "pen", 10, 150, "2025-03-20"),
        rq("R2", "hr", "acme", "pen", 5, 150, "2025-03-05"),
        rq("R3", "ops", "acme", "ink", 2, 1200, "2025-03-12"),
    ]
    pos, deferred = consolidate(reqs)
    assert deferred == []
    assert len(pos) == 1
    po = pos[0]
    assert po["po"] == "PO-001" and po["vendor"] == "acme"
    assert po["lines"] == [
        {"sku": "ink", "unit_price": 1200, "qty": 2, "amount": 2400, "reqs": ["R3"]},
        {"sku": "pen", "unit_price": 150, "qty": 15, "amount": 2250, "reqs": ["R1", "R2"]},
    ]
    assert po["total"] == 4650
    assert po["need_by"] == "2025-03-05"
    assert po["reqs"] == ["R1", "R2", "R3"]
    assert po["over_limit"] is False
    assert po["dept_split"] == {"ops": 1500 + 2400, "hr": 750}


def test_same_sku_different_price_not_merged():
    reqs = [rq("R1", "a", "v", "bolt", 100, 10), rq("R2", "a", "v", "bolt", 100, 12), rq("R3", "b", "v", "bolt", 50, 10)]
    pos, _ = consolidate(reqs)
    assert pos[0]["lines"] == [
        {"sku": "bolt", "unit_price": 10, "qty": 150, "amount": 1500, "reqs": ["R1", "R3"]},
        {"sku": "bolt", "unit_price": 12, "qty": 100, "amount": 1200, "reqs": ["R2"]},
    ]
    assert pos[0]["total"] == 2700
    assert pos[0]["dept_split"] == {"a": 2200, "b": 500}


def test_vendor_order_and_numbering():
    reqs = [rq("R1", "a", "zeta", "x", 1, 100), rq("R2", "a", "alpha", "y", 1, 200), rq("R3", "a", "mid", "z", 1, 300)]
    pos, _ = consolidate(reqs)
    assert [(p["po"], p["vendor"]) for p in pos] == [("PO-001", "alpha"), ("PO-002", "mid"), ("PO-003", "zeta")]


def test_min_po_defers_whole_vendor_inclusive():
    reqs = [
        rq("R9", "a", "tiny", "x", 1, 400),
        rq("R2", "a", "tiny", "y", 1, 500),
        rq("R5", "a", "edge", "x", 1, 1000),
        rq("R1", "a", "big", "x", 10, 1000),
    ]
    pos, deferred = consolidate(reqs, min_po=1000)
    assert [p["vendor"] for p in pos] == ["big", "edge"]
    assert [p["po"] for p in pos] == ["PO-001", "PO-002"]
    assert deferred == ["R2", "R9"]


def test_min_po_uses_vendor_total_not_split_pos():
    reqs = [rq("R1", "a", "v", "a", 1, 600), rq("R2", "a", "v", "b", 1, 600)]
    pos, deferred = consolidate(reqs, min_po=1000, approval_limit=700)
    assert deferred == []
    assert [p["total"] for p in pos] == [600, 600]


def test_split_greedy_inclusive_limit():
    reqs = [rq("R1", "a", "v", "a", 1, 400), rq("R2", "a", "v", "b", 1, 600), rq("R3", "a", "v", "c", 1, 100),
            rq("R4", "a", "v", "d", 1, 900)]
    pos, _ = consolidate(reqs, approval_limit=1000)
    assert [[ln["sku"] for ln in p["lines"]] for p in pos] == [["a", "b"], ["c", "d"]]
    assert [p["total"] for p in pos] == [1000, 1000]
    assert [p["over_limit"] for p in pos] == [False, False]
    assert [p["po"] for p in pos] == ["PO-001", "PO-002"]


def test_split_is_greedy_not_best_fit():
    reqs = [rq("R1", "a", "v", "a", 1, 700), rq("R2", "a", "v", "b", 1, 500), rq("R3", "a", "v", "c", 1, 300)]
    pos, _ = consolidate(reqs, approval_limit=1000)
    assert [[ln["sku"] for ln in p["lines"]] for p in pos] == [["a"], ["b", "c"]]


def test_single_line_over_limit_stays_alone():
    reqs = [rq("R1", "a", "v", "a", 1, 300), rq("R2", "a", "v", "b", 1, 5000), rq("R3", "a", "v", "c", 1, 200)]
    pos, _ = consolidate(reqs, approval_limit=1000)
    assert [[ln["sku"] for ln in p["lines"]] for p in pos] == [["a"], ["b"], ["c"]]
    assert [p["over_limit"] for p in pos] == [False, True, False]
    assert pos[1]["total"] == 5000


def test_numbering_continues_across_vendors_after_split():
    reqs = [rq("R1", "a", "a1", "x", 1, 600), rq("R2", "a", "a1", "y", 1, 600), rq("R3", "a", "b1", "x", 1, 10)]
    pos, _ = consolidate(reqs, approval_limit=1000)
    assert [(p["po"], p["vendor"]) for p in pos] == [("PO-001", "a1"), ("PO-002", "a1"), ("PO-003", "b1")]


def test_need_by_earliest_and_reqs_of_split_po_only():
    reqs = [rq("R1", "a", "v", "a", 1, 600, "2025-05-01"), rq("R2", "b", "v", "b", 1, 600, "2025-04-01"),
            rq("R3", "c", "v", "b", 1, 600, "2025-02-01")]
    pos, _ = consolidate(reqs, approval_limit=1000)
    assert pos[0]["reqs"] == ["R1"] and pos[0]["need_by"] == "2025-05-01"
    assert pos[1]["reqs"] == ["R2", "R3"] and pos[1]["need_by"] == "2025-02-01"
    assert pos[1]["dept_split"] == {"b": 600, "c": 600}


def test_validation():
    good = rq("R1", "a", "v", "a", 1, 600)
    for bad in (rq("R2", "a", "v", "a", 0, 10), rq("R2", "a", "v", "a", -1, 10), rq("R2", "a", "v", "a", 1, -10),
                rq("R2", "a", "v", "a", 1, 10, "2025-13-01"), rq("R2", "a", "v", "a", 1, 10, "tomorrow")):
        with pytest.raises(ValueError):
            consolidate([good, bad])
    pos, _ = consolidate([rq("R1", "a", "v", "free", 3, 0)])
    assert pos[0]["total"] == 0
