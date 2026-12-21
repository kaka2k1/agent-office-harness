import pytest

from journal import Journal


def sample():
    j = Journal()
    j.post("e1", [("cash", 100000, 0), ("capital", 0, 100000)])
    j.post("e2", [("inventory", 40000, 0), ("cash", 0, 25000), ("payable", 0, 15000)])
    return j


def test_balances_and_entries_order():
    j = sample()
    assert j.entries() == ["e1", "e2"]
    assert j.balance("cash") == 75000
    assert j.balance("capital") == -100000
    assert j.balance("inventory") == 40000
    assert j.balance("payable") == -15000
    assert j.balance("never-used") == 0


def test_trial_balance_sorted_and_one_sided():
    j = sample()
    assert j.trial_balance() == [
        ("capital", 0, 100000),
        ("cash", 75000, 0),
        ("inventory", 40000, 0),
        ("payable", 0, 15000),
    ]
    tb = j.trial_balance()
    assert sum(r[1] for r in tb) == sum(r[2] for r in tb)


def test_trial_balance_empty_journal():
    assert Journal().trial_balance() == []


def test_unbalanced_entry_rejected_and_state_unchanged():
    j = sample()
    with pytest.raises(ValueError):
        j.post("bad", [("cash", 500, 0), ("sales", 0, 400)])
    assert j.entries() == ["e1", "e2"]
    assert j.balance("sales") == 0
    assert all(r[0] != "sales" for r in j.trial_balance())
    # the id was not consumed
    j.post("bad", [("cash", 500, 0), ("sales", 0, 500)])
    assert j.balance("sales") == -500


@pytest.mark.parametrize("lines", [
    [("a", 100, 0)],                                  # single line
    [],                                               # nothing
    [("a", 100, 100), ("b", 0, 0)],                   # both sides on one line, zero on the other
    [("a", 0, 0), ("b", 0, 0)],                       # zero lines
    [("a", -100, 0), ("b", 0, -100)],                 # negatives
    [("", 100, 0), ("b", 0, 100)],                    # empty account
    [("a", 1.5, 0), ("b", 0, 1.5)],                   # floats
])
def test_invalid_lines_rejected(lines):
    j = Journal()
    with pytest.raises(ValueError):
        j.post("x", lines)
    assert j.entries() == []


def test_duplicate_entry_id_rejected():
    j = sample()
    with pytest.raises(ValueError):
        j.post("e1", [("a", 1, 0), ("b", 0, 1)])


def test_same_account_on_both_sides_in_one_entry_is_allowed():
    j = Journal()
    j.post("t", [("cash", 10, 0), ("cash", 0, 4), ("fee", 0, 6)])
    assert j.balance("cash") == 6
    assert j.trial_balance() == [("cash", 6, 0), ("fee", 0, 6)]


def test_statement_running_balance_in_posting_order():
    j = sample()
    j.post("e3", [("cash", 0, 80000), ("rent", 80000, 0)])
    assert j.statement("cash") == [
        ("e1", 100000, 0, 100000),
        ("e2", 0, 25000, 75000),
        ("e3", 0, 80000, -5000),
    ]
    assert j.statement("unknown") == []


def test_statement_one_row_per_line():
    j = Journal()
    j.post("t", [("cash", 10, 0), ("cash", 0, 4), ("fee", 0, 6)])
    assert j.statement("cash") == [("t", 10, 0, 10), ("t", 0, 4, 6)]


def test_reverse_posts_mirror_entry():
    j = sample()
    rid = j.reverse("e2")
    assert rid == "e2-R"
    assert j.entries() == ["e1", "e2", "e2-R"]
    assert j.balance("cash") == 100000
    assert j.statement("inventory") == [("e2", 40000, 0, 40000), ("e2-R", 0, 40000, 0)]


def test_reversed_accounts_stay_in_trial_balance_with_zero():
    j = sample()
    j.reverse("e2")
    assert j.trial_balance() == [
        ("capital", 0, 100000),
        ("cash", 100000, 0),
        ("inventory", 0, 0),
        ("payable", 0, 0),
    ]


def test_reverse_errors():
    j = sample()
    with pytest.raises(KeyError):
        j.reverse("zzz")
    j.reverse("e1")
    with pytest.raises(ValueError):
        j.reverse("e1")        # already reversed
    with pytest.raises(ValueError):
        j.reverse("e1-R")      # a reversal cannot be reversed
    assert j.entries() == ["e1", "e2", "e1-R"]


def test_account_names_are_trimmed():
    j = Journal()
    j.post("t", [("  cash ", 5, 0), ("sales", 0, 5)])
    assert j.balance("cash") == 5
    assert j.trial_balance()[0][0] == "cash"
