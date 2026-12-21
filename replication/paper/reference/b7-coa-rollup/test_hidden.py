import pytest

from coa import Chart, parse_code


def build():
    c = Chart()
    c.add("1", "Assets", "asset")
    c.add("1.1", "Cash", "asset")
    c.add("1.1.1", "Petty cash", "asset")
    c.add("1.1.2", "Bank", "asset")
    c.add("1.10", "Receivables", "asset")
    c.add("1.2", "Inventory", "asset")
    c.add("2", "Liabilities", "liability")
    c.add("2.1", "Payables", "liability")
    c.add("10", "Expenses", "expense")
    return c


def test_parse_code():
    assert parse_code("6") == (6,)
    assert parse_code("6.10.3") == (6, 10, 3)
    assert parse_code("0.0") == (0, 0)
    assert parse_code("1234") == (1234,)


@pytest.mark.parametrize("bad", ["", "6.", ".6", "6..1", "06", "6.01", "12345", "a", "6.x", " 6", "6 ", "-1", "6.1."])
def test_parse_code_invalid(bad):
    with pytest.raises(ValueError):
        parse_code(bad)


def test_children_numeric_order():
    c = build()
    assert c.children("1") == ["1.1", "1.2", "1.10"]
    assert c.children("1.1") == ["1.1.1", "1.1.2"]
    assert c.children("1.1.1") == []
    with pytest.raises(KeyError):
        c.children("9")


def test_ancestors():
    c = build()
    assert c.ancestors("1.1.2") == ["1", "1.1"]
    assert c.ancestors("1") == []
    with pytest.raises(KeyError):
        c.ancestors("3.1")


def test_rollup_all_levels():
    c = build()
    c.post("1.1.1", 5000)
    c.post("1.1.2", 120000)
    c.post("1.10", 700)
    c.post("1.2", 300)
    c.post("2.1", -126000)
    assert c.balance("1.1") == 125000
    assert c.balance("1") == 126000
    assert c.balance("2") == -126000
    assert c.balance("10") == 0
    c.post("1.1.1", -2000)
    assert c.balance("1") == 124000


def test_post_only_to_leaf():
    c = build()
    with pytest.raises(ValueError):
        c.post("1", 100)
    with pytest.raises(ValueError):
        c.post("1.1", 100)
    with pytest.raises(KeyError):
        c.post("7", 100)
    with pytest.raises(ValueError):
        c.post("1.2", 1.5)
    assert c.balance("1") == 0


def test_cannot_add_child_under_posted_account():
    c = build()
    c.post("1.2", 400)
    with pytest.raises(ValueError):
        c.add("1.2.1", "Raw materials", "asset")
    c.post("1.2", -400)
    with pytest.raises(ValueError):
        c.add("1.2.1", "Raw materials", "asset")
    c.add("2.1.1", "Trade payables", "liability")
    assert c.children("2.1") == ["2.1.1"]


def test_add_validation():
    c = build()
    with pytest.raises(ValueError):
        c.add("1", "dup", "asset")
    with pytest.raises(ValueError):
        c.add("3.1", "orphan", "asset")
    with pytest.raises(ValueError):
        c.add("1.3", "wrong kind", "liability")
    with pytest.raises(ValueError):
        c.add("1.3", "bad kind", "income")
    with pytest.raises(ValueError):
        c.add("1.03", "zero lead", "asset")
    assert "1.3" not in c.children("1")


def test_trial_balance_order():
    c = build()
    c.post("1.1.2", 100)
    c.post("2.1", -100)
    tb = c.trial_balance()
    assert [row[0] for row in tb] == ["1", "1.1", "1.1.1", "1.1.2", "1.2", "1.10", "2", "2.1", "10"]
    assert tb[0] == ("1", "Assets", 100)
    assert tb[3] == ("1.1.2", "Bank", 100)
    assert tb[-1] == ("10", "Expenses", 0)


def test_totals_by_kind_and_balanced():
    c = build()
    assert c.totals_by_kind() == {"asset": 0, "liability": 0, "expense": 0}
    assert c.is_balanced()
    c.post("1.1.2", 900)
    c.post("2.1", -500)
    assert c.totals_by_kind() == {"asset": 900, "liability": -500, "expense": 0}
    assert not c.is_balanced()
    c.post("10", 0)
    c.post("2.1", -400)
    assert c.is_balanced()


def test_empty_chart():
    c = Chart()
    assert c.trial_balance() == []
    assert c.totals_by_kind() == {}
    assert c.is_balanced()
