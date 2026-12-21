import pytest

from usage import bucket_label, busiest_bucket, heatmap, room_report, usage_by_bucket


def S(room, start, end):
    return {"room": room, "start": start, "end": end}


def test_usage_by_bucket_splits_sessions():
    assert usage_by_bucket([S("A", 530, 620)]) == {8: 10, 9: 60, 10: 20}
    assert usage_by_bucket([S("A", 60, 120), S("B", 90, 100)]) == {1: 70}


def test_usage_cumulates_and_orders():
    u = usage_by_bucket([S("B", 600, 630), S("A", 0, 30), S("A", 20, 50)])
    assert list(u) == [0, 10]
    assert u == {0: 60, 10: 30}


def test_bad_sessions():
    for bad in (S("A", 10, 10), S("A", 20, 10), S("A", -5, 10)):
        with pytest.raises(ValueError):
            usage_by_bucket([bad])


def test_busiest():
    assert busiest_bucket([]) is None
    assert busiest_bucket([S("A", 0, 30), S("A", 60, 90)]) == (0, 30)
    assert busiest_bucket([S("A", 0, 30), S("A", 60, 100)]) == (1, 40)


def test_label():
    assert bucket_label(0) == "D0 00:00-01:00"
    assert bucket_label(23) == "D0 23:00-24:00"
    assert bucket_label(24) == "D1 00:00-01:00"


def test_room_report_and_heatmap():
    r = room_report([S("B", 0, 90), S("A", 100, 130), S("B", 200, 210)])
    assert list(r) == ["A", "B"]
    assert r["B"] == {"minutes": 100, "sessions": 2, "buckets": {0: 60, 1: 30, 3: 10}}
    assert r["A"]["buckets"] == {1: 20, 2: 10}
    h = heatmap([S("B", 0, 90), S("A", 100, 130)])
    assert h == {"first": 0, "rooms": {"A": [0, 20, 10], "B": [60, 30, 0]}}
    assert heatmap([]) == {"first": None, "rooms": {}}
