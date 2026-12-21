import pytest

from parking import fee, format_duration, parking_report, ticket_fee


def test_fee_started_hours():
    assert fee(0, 300) == 0
    assert fee(1, 300) == 300
    assert fee(60, 300) == 300
    assert fee(61, 300) == 600


def test_format_duration():
    assert format_duration(0) == "0h00"
    assert format_duration(125) == "2h05"
    with pytest.raises(ValueError):
        format_duration(-1)


def test_fee_negative():
    with pytest.raises(ValueError):
        fee(-1, 300)


def test_fee_daily_cap():
    assert fee(1439, 300, daily_cap=2000) == 2000
    assert fee(1440, 300, daily_cap=2000) == 2000
    assert fee(1500, 300, daily_cap=2000) == 2300
    assert fee(120, 300, daily_cap=2000) == 600


def test_ticket_fee():
    assert ticket_fee({"plate": "A", "entry": 100, "exit": 190}, 200) == 400
    with pytest.raises(ValueError):
        ticket_fee({"plate": "A", "entry": 100, "exit": 90}, 200)


def test_report():
    tickets = [{"plate": "A", "entry": 0, "exit": 30},
               {"plate": "B", "entry": 10, "exit": 130},
               {"plate": "A", "entry": 500, "exit": 561}]
    r = parking_report(tickets, 100)
    assert r["count"] == 3
    assert r["total"] == 100 + 200 + 200
    assert r["by_plate"] == {"A": 300, "B": 200}
