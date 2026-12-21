import fleet
from fleet import due_items, fleet_due, is_due, next_due, service, summary

OIL = {"name": "oil", "every_km": 10000, "every_days": 180}
TIRES = {"name": "tires", "every_km": 40000}
INSP = {"name": "inspection", "every_days": 365}
RULES = [OIL, TIRES, INSP]

A = {"id": "a1", "odometer_km": 25000, "last_service": {"oil": 15000, "tires": 0},
     "last_service_day": {"oil": 100, "inspection": 50}}
B = {"id": "b2", "odometer_km": 20000, "last_service": {"oil": 15000, "tires": 0},
     "last_service_day": {"oil": 100}}
C = {"id": "c3", "odometer_km": 60000, "last_service": {}}


def test_is_due_km_or_days():
    assert is_due(A, OIL) is True                    # km 10000 >= 10000, no today
    assert is_due(A, OIL, today=250) is True
    assert is_due(B, OIL) is False
    assert is_due(B, OIL, today=279) is False        # 179 days
    assert is_due(B, OIL, today=280) is True         # 180 days: inclusive
    assert is_due(B, OIL, today=None) is False


def test_days_only_rule_needs_today():
    assert is_due(A, INSP) is False
    assert is_due(A, INSP, today=414) is False
    assert is_due(A, INSP, today=415) is True        # 365 days since day 50
    assert is_due(B, INSP, today=364) is False
    assert is_due(B, INSP, today=365) is True        # missing last_service_day -> day 0


def test_km_only_rule_ignores_today():
    assert is_due(C, TIRES, today=1) is True
    assert is_due(B, TIRES, today=10 ** 6) is False


def test_due_items_and_reasons():
    assert due_items(A, RULES) == ["oil"]
    assert due_items(A, RULES, today=415) == ["oil", "inspection"]
    assert fleet.due_reasons(A, RULES, today=250) == {"oil": "km"}
    assert fleet.due_reasons(A, RULES, today=415) == {"oil": "both", "inspection": "days"}
    assert fleet.due_reasons(B, RULES, today=280) == {"oil": "days"}
    assert fleet.due_reasons(B, RULES) == {}
    assert fleet.due_reasons(C, RULES) == {"oil": "km", "tires": "km"}


def test_remaining_helpers():
    assert fleet.km_remaining(A, OIL) == 0
    assert fleet.km_remaining(A, TIRES) == 15000
    assert fleet.km_remaining(A, INSP) is None
    assert fleet.days_remaining(A, OIL, 250) == 30
    assert fleet.days_remaining(A, INSP, 250) == 165
    assert fleet.days_remaining(A, INSP, 500) == -85
    assert fleet.days_remaining(A, TIRES, 250) is None
    assert fleet.days_remaining(B, INSP, 250) == 115


def test_service_records_day_only_when_given():
    v = {"id": "x", "odometer_km": 20000, "last_service": {"oil": 1}}
    assert service(v, "oil", today=300) is v
    assert v["last_service"]["oil"] == 20000
    assert v["last_service_day"]["oil"] == 300
    assert is_due(v, OIL, today=479) is False
    assert is_due(v, OIL, today=480) is True
    w = {"id": "y", "odometer_km": 5, "last_service_day": {"oil": 7}}
    service(w, "oil")
    assert w["last_service"] == {"oil": 5}
    assert w["last_service_day"] == {"oil": 7}
    service(w, "tires", today=9)
    assert w["last_service_day"] == {"oil": 7, "tires": 9}


def test_next_due_skips_time_only_rules():
    assert next_due(A, [INSP, TIRES, OIL]) == ("oil", 0)
    assert next_due(A, [INSP]) is None
    assert next_due(A, [TIRES]) == ("tires", 15000)


def test_days_until_due():
    assert fleet.days_until_due(A, OIL, 250, km_per_day=100) == 0          # km part 0 days
    assert fleet.days_until_due(B, OIL, 250, km_per_day=100) == 30         # days 30 < km 50
    assert fleet.days_until_due(B, OIL, 200, km_per_day=100) == 50         # km 50 < days 80
    assert fleet.days_until_due(B, OIL, 200) == 80                         # no km_per_day
    assert fleet.days_until_due(B, OIL, 200, km_per_day=0) == 80
    assert fleet.days_until_due(B, TIRES, 200, km_per_day=300) == 67       # 20000/300 = 66.7 -> 67
    assert fleet.days_until_due(B, TIRES, 200) is None
    assert fleet.days_until_due(B, INSP, 200, km_per_day=100) == 165
    od = {"id": "o", "odometer_km": 26000, "last_service": {"oil": 15000}}
    assert fleet.days_until_due(od, {"name": "oil", "every_km": 10000}, 5, km_per_day=300) == -3
    assert fleet.days_until_due(od, {"name": "oil", "every_km": 10000}, 5, km_per_day=3000) == 0
    assert fleet.days_until_due(od, {"name": "oil", "every_km": 10000}, 5, km_per_day=400) == -2


def test_next_due_days():
    assert fleet.next_due_days(B, RULES, 250, km_per_day=100) == ("oil", 30)
    assert fleet.next_due_days(B, [TIRES, INSP], 250, km_per_day=100) == ("inspection", 115)
    assert fleet.next_due_days(B, [TIRES, INSP], 250) == ("inspection", 115)
    assert fleet.next_due_days(B, [TIRES], 250) is None
    assert fleet.next_due_days(B, [], 250) is None
    tie_rules = [{"name": "p", "every_days": 10}, {"name": "q", "every_days": 10}]
    assert fleet.next_due_days({"id": "t", "odometer_km": 0}, tie_rules, 4) == ("p", 6)


def test_fleet_due_and_summary_with_today():
    vs = [C, B, A]
    assert fleet_due(vs, RULES) == {"a1": ["oil"], "c3": ["oil", "tires"]}
    res = fleet_due(vs, RULES, today=280)
    assert res == {"a1": ["oil"], "b2": ["oil"], "c3": ["oil", "tires"]}
    assert list(res) == ["a1", "b2", "c3"]
    s = summary(vs, RULES, today=365)
    assert s["due_count"] == 6
    assert s["vehicles_due"] == ["a1", "b2", "c3"]
    assert s["by_rule"] == {"oil": 3, "tires": 1, "inspection": 2}
    s0 = summary(vs, RULES)
    assert s0 == {"due_count": 3, "vehicles_due": ["a1", "c3"], "by_rule": {"oil": 2, "tires": 1}}
