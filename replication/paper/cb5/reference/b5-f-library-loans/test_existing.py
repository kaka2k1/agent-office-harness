from loans import days_late, due_date, fine_cents, member_fines, overdue_report

LOANS = [
    {"item": "Dune", "member": "M1", "out": "2024-03-01", "returned": "2024-03-20"},
    {"item": "Emma", "member": "M2", "out": "2024-03-01", "returned": "2024-03-10"},
    {"item": "Ulysses", "member": "M2", "out": "2024-02-20", "returned": None},
    {"item": "Atlas", "member": "M3", "out": "2024-02-20"},
]


def test_due_date():
    assert due_date("2024-02-20") == "2024-03-05"
    assert due_date("2024-03-01", 7) == "2024-03-08"


def test_days_late():
    assert days_late(LOANS[0], "2024-04-01") == 5
    assert days_late(LOANS[1], "2024-04-01") == 0
    assert days_late(LOANS[2], "2024-03-10") == 5
    assert days_late(LOANS[2], "2024-03-05") == 0
    assert days_late(LOANS[2], "2024-03-06", loan_days=21) == 0


def test_fines():
    assert fine_cents(LOANS[0], "2024-04-01") == 125
    assert fine_cents(LOANS[0], "2024-04-01", rate_cents=10) == 50
    assert member_fines(LOANS, "2024-03-10") == {"M1": 125, "M2": 125, "M3": 125}


def test_overdue_report():
    rows = overdue_report(LOANS, "2024-03-10")
    assert [r["item"] for r in rows] == ["Atlas", "Ulysses"]
    assert rows[0] == {"item": "Atlas", "member": "M3", "days_late": 5, "fine_cents": 125}
    assert overdue_report(LOANS, "2024-03-05") == []
