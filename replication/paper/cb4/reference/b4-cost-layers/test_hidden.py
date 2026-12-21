import pytest

from costlayers import CostLedger, moving_average_costs, run_events


def make():
    led = CostLedger()
    led.receive(10, 100)
    led.receive(10, 120)
    led.receive(10, 150)
    return led


def test_receive_and_totals():
    led = make()
    assert led.layers() == [(10, 100), (10, 120), (10, 150)]
    assert led.on_hand() == 30
    assert led.value() == 3700
    assert CostLedger().on_hand() == 0 and CostLedger().value() == 0


def test_receive_same_cost_as_newest_merges():
    led = CostLedger()
    led.receive(5, 120)
    led.receive(5, 120)
    led.receive(4, 100)
    led.receive(3, 120)                  # newest layer is 100, so no merge
    assert led.layers() == [(10, 120), (4, 100), (3, 120)]


def test_receive_validation():
    led = CostLedger()
    for args in [(0, 100), (-1, 100), (5, -1)]:
        with pytest.raises(ValueError):
            led.receive(*args)
    assert led.layers() == []
    led.receive(1, 0)                    # free stock is allowed
    assert led.layers() == [(1, 0)]


def test_issue_takes_oldest_first_across_layers():
    led = make()
    r = led.issue(12)
    assert r == {"cost": 1240, "taken": [(10, 100), (2, 120)]}
    assert led.layers() == [(8, 120), (10, 150)]
    r = led.issue(8)
    assert r == {"cost": 960, "taken": [(8, 120)]}
    assert led.layers() == [(10, 150)]


def test_issue_everything_and_validation():
    led = make()
    r = led.issue(30)
    assert r["cost"] == 3700
    assert led.layers() == [] and led.on_hand() == 0
    with pytest.raises(ValueError):
        led.issue(0)
    with pytest.raises(ValueError):
        led.issue(-2)


def test_issue_more_than_on_hand_is_atomic():
    led = make()
    led.issue(5)
    before = led.layers()
    with pytest.raises(ValueError):
        led.issue(26)
    assert led.layers() == before
    assert led.on_hand() == 25
    assert led.value() == 3200


def test_avg_cost_half_up():
    led = make()
    assert led.avg_cost() == 123                       # 3700 / 30 = 123.33
    e = CostLedger()
    assert e.avg_cost() is None
    e.receive(1, 1)
    e.receive(1, 2)
    assert e.avg_cost() == 2                           # 1.5 -> 2


def test_unissue_restores_front_in_original_order():
    led = make()
    r = led.issue(12)
    led.unissue(r["taken"])
    assert led.layers() == [(10, 100), (10, 120), (10, 150)]
    assert led.value() == 3700


def test_unissue_partial_return_merges_with_front_layer():
    led = make()
    r = led.issue(12)                  # leaves (8,120), (10,150)
    led.unissue([(2, 120)])
    assert led.layers() == [(10, 120), (10, 150)]
    led.unissue(r["taken"][:1])
    assert led.layers() == [(10, 100), (10, 120), (10, 150)]


def test_unissue_goes_to_front_not_back():
    led = CostLedger()
    led.receive(5, 200)
    led.unissue([(3, 100)])
    assert led.layers() == [(3, 100), (5, 200)]
    assert led.issue(4)["cost"] == 3 * 100 + 1 * 200


def test_unissue_validation_leaves_ledger_unchanged():
    led = make()
    with pytest.raises(ValueError):
        led.unissue([(2, 100), (0, 120)])
    assert led.layers() == [(10, 100), (10, 120), (10, 150)]


def test_write_down_caps_unit_cost_and_merges():
    led = make()
    lost = led.write_down(120)
    assert lost == 10 * 30
    assert led.layers() == [(10, 100), (20, 120)]
    assert led.write_down(500) == 0
    assert led.layers() == [(10, 100), (20, 120)]


def test_run_events():
    ev = [("receive", 3, 100), ("receive", 3, 101), ("issue", 2), ("receive", 2, 103),
          ("issue", 4), ("issue", 2)]
    assert run_events(ev) == {"issues": [200, 403, 206], "closing_qty": 0, "closing_value": 0}
    assert run_events([("receive", 4, 10), ("issue", 1)]) == {"issues": [10], "closing_qty": 3, "closing_value": 30}
    with pytest.raises(ValueError):
        run_events([("receive", 1, 10), ("issue", 2)])
    with pytest.raises(ValueError):
        run_events([("sell", 1)])


def test_moving_average_costs():
    ev = [("receive", 3, 100), ("receive", 3, 101), ("issue", 2), ("receive", 2, 103),
          ("issue", 4), ("issue", 2)]
    assert moving_average_costs(ev) == [201, 405, 203]
    assert moving_average_costs([("receive", 3, 100), ("issue", 1), ("issue", 2)]) == [100, 200]


def test_moving_average_half_up_and_last_issue_takes_remainder():
    # value 201 / qty 2: first issue 100.5 -> 101, the issue that empties the stock takes the rest
    ev = [("receive", 1, 100), ("receive", 1, 101), ("issue", 1), ("issue", 1)]
    assert moving_average_costs(ev) == [101, 100]
    with pytest.raises(ValueError):
        moving_average_costs([("receive", 1, 10), ("issue", 2)])
    with pytest.raises(ValueError):
        moving_average_costs([("receive", 0, 10)])
    with pytest.raises(ValueError):
        moving_average_costs([("burn", 1)])
