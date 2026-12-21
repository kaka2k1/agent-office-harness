import pytest

from vat import breakdown, gross_from_net, line_split, net_of, vat_of


def test_net_and_vat_of_exact_and_rounded():
    assert net_of(1100, 10) == 1000 and vat_of(1100, 10) == 100
    assert net_of(1000, 10) == 909 and vat_of(1000, 10) == 91
    assert net_of(105, 5) == 100
    assert net_of(500, 0) == 500 and vat_of(500, 0) == 0
    assert net_of(1, 10) == 1 and vat_of(1, 10) == 0       # 0.909 -> 1


def test_net_of_half_rounds_up():
    assert net_of(3, 20) == 3     # 2.5 -> 3
    assert net_of(9, 20) == 8     # 7.5 -> 8
    assert vat_of(3, 20) == 0 and vat_of(9, 20) == 1


def test_net_of_negative_half_away_from_zero():
    assert net_of(-3, 20) == -3
    assert net_of(-9, 20) == -8
    assert net_of(-1000, 10) == -909


def test_rate_validation():
    with pytest.raises(ValueError):
        net_of(100, -1)
    with pytest.raises(ValueError):
        gross_from_net(100, -5)


def test_gross_from_net():
    assert gross_from_net(1000, 10) == 1100
    assert gross_from_net(1000, 8) == 1080
    assert gross_from_net(1005, 10) == 1106   # vat 100.5 -> 101
    assert gross_from_net(5, 10) == 6         # vat 0.5 -> 1
    assert gross_from_net(777, 0) == 777


def test_breakdown_rounds_per_rate_group_not_per_line():
    lines = [{"gross": 5, "rate": 10}, {"gross": 5, "rate": 10}, {"gross": 5, "rate": 10},
             {"gross": 1050, "rate": 5}, {"gross": 200, "rate": 0}]
    r = breakdown(lines)
    assert r["rows"] == [
        {"rate": 0, "gross": 200, "net": 200, "vat": 0},
        {"rate": 5, "gross": 1050, "net": 1000, "vat": 50},
        {"rate": 10, "gross": 15, "net": 14, "vat": 1},
    ]
    assert r["totals"] == {"gross": 1265, "net": 1214, "vat": 51}


def test_breakdown_with_returns_and_empty():
    r = breakdown([{"gross": 1100, "rate": 10}, {"gross": -330, "rate": 10}])
    assert r["rows"] == [{"rate": 10, "gross": 770, "net": 700, "vat": 70}]
    assert breakdown([{"gross": -3, "rate": 20}])["rows"] == [{"rate": 20, "gross": -3, "net": -3, "vat": 0}]
    assert breakdown([]) == {"rows": [], "totals": {"gross": 0, "net": 0, "vat": 0}}


def test_line_split_ties_go_to_earlier_lines():
    lines = [{"gross": 5, "rate": 10}] * 3
    assert line_split(lines) == [(5, 0), (5, 0), (4, 1)]


def test_line_split_largest_remainder():
    lines = [{"gross": 7, "rate": 10}, {"gross": 3, "rate": 10}, {"gross": 9, "rate": 10}]
    assert line_split(lines) == [(6, 1), (3, 0), (8, 1)]


def test_line_split_mixed_rates_keep_input_order():
    lines = [{"gross": 105, "rate": 5}, {"gross": 5, "rate": 10}, {"gross": 5, "rate": 10}]
    assert line_split(lines) == [(100, 5), (5, 0), (4, 1)]


def test_line_split_sums_match_breakdown():
    lines = [{"gross": g, "rate": r} for g, r in
             [(199, 10), (349, 10), (1299, 5), (89, 10), (459, 8), (999, 8), (15, 0), (61, 5), (777, 10), (3, 8)]]
    parts = line_split(lines)
    rows = {row["rate"]: row for row in breakdown(lines)["rows"]}
    for rate, row in rows.items():
        idx = [i for i, ln in enumerate(lines) if ln["rate"] == rate]
        assert sum(parts[i][0] for i in idx) == row["net"]
        assert sum(parts[i][1] for i in idx) == row["vat"]
    for (net, vat), ln in zip(parts, lines):
        assert net + vat == ln["gross"] and net >= 0 and vat >= 0


def test_line_split_rejects_negative():
    with pytest.raises(ValueError):
        line_split([{"gross": -5, "rate": 10}])
    assert line_split([]) == []
