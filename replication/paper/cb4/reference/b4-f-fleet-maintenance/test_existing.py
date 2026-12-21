from fleet import due_items, fleet_due, is_due, km_remaining, next_due, service, summary

OIL = {"name": "oil", "every_km": 10000}
TIRES = {"name": "tires", "every_km": 40000}
BRAKES = {"name": "brakes", "every_km": 30000}


def car(vid, odo, last=None):
    return {"id": vid, "odometer_km": odo, "last_service": dict(last or {})}


def test_is_due_threshold_inclusive():
    assert is_due(car("a", 9999), OIL) is False
    assert is_due(car("a", 10000), OIL) is True
    assert is_due(car("a", 25000, {"oil": 15000}), OIL) is True
    assert is_due(car("a", 24999, {"oil": 15000}), OIL) is False


def test_due_items_order():
    v = car("a", 45000, {"oil": 40000})
    assert due_items(v, [OIL, TIRES, BRAKES]) == ["tires", "brakes"]


def test_km_remaining():
    v = car("a", 12000, {"oil": 5000})
    assert km_remaining(v, OIL) == 3000
    assert km_remaining(v, TIRES) == 28000
    assert km_remaining(car("b", 26000), OIL) == -16000


def test_service_resets():
    v = car("a", 31000)
    assert service(v, "oil") is v
    assert v["last_service"]["oil"] == 31000
    assert is_due(v, OIL) is False
    bare = {"id": "z", "odometer_km": 100}
    service(bare, "oil")
    assert bare["last_service"] == {"oil": 100}


def test_next_due():
    v = car("a", 25000, {"oil": 20000, "tires": 0})
    assert next_due(v, [TIRES, OIL, BRAKES]) == ("oil", 5000)
    assert next_due(v, []) is None
    tie = [{"name": "x", "every_km": 7}, {"name": "y", "every_km": 7}]
    assert next_due(car("c", 0), tie) == ("x", 7)


def test_fleet_due_and_summary():
    vs = [car("v2", 50000), car("v1", 5000), car("v3", 12000, {"oil": 1000})]
    rules = [OIL, TIRES]
    assert fleet_due(vs, rules) == {"v2": ["oil", "tires"], "v3": ["oil"]}
    assert list(fleet_due(vs, rules)) == ["v2", "v3"]
    s = summary(vs, rules)
    assert s == {"due_count": 3, "vehicles_due": ["v2", "v3"], "by_rule": {"oil": 2, "tires": 1}}
