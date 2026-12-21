import pytest

from usage import bucket_label, busiest_bucket, heatmap, room_report, usage_by_bucket

SESS = [
    {"room": "A", "start": 540, "end": 600},
    {"room": "B", "start": 555, "end": 585},
]


def test_default_is_sixty():
    assert usage_by_bucket(SESS) == {9: 90}
    assert usage_by_bucket(SESS, bucket_minutes=60) == {9: 90}
    assert bucket_label(9) == "D0 09:00-10:00"


def test_thirty_minute_buckets_split_by_overlap():
    assert usage_by_bucket(SESS, bucket_minutes=30) == {18: 45, 19: 45}
    assert usage_by_bucket([{"room": "A", "start": 555, "end": 585}], 30) == {18: 15, 19: 15}


def test_ninety_minute_buckets():
    assert usage_by_bucket(SESS, bucket_minutes=90) == {6: 90}
    assert usage_by_bucket([{"room": "A", "start": 80, "end": 100}], 90) == {0: 10, 1: 10}


def test_midnight_crossing_and_day_sized_bucket():
    s = [{"room": "A", "start": 1430, "end": 1450}]
    assert usage_by_bucket(s, 60) == {23: 10, 24: 10}
    assert usage_by_bucket(s, 1440) == {0: 10, 1: 10}
    assert usage_by_bucket(s, 15) == {95: 10, 96: 10}
    assert usage_by_bucket([{"room": "A", "start": 0, "end": 3}], 1) == {0: 1, 1: 1, 2: 1}


def test_invalid_bucket_minutes():
    for bad in (0, -60, 7, 1.5, 25, 1441):
        with pytest.raises(ValueError):
            usage_by_bucket(SESS, bad)
    with pytest.raises(ValueError):
        usage_by_bucket([], 7)
    with pytest.raises(ValueError):
        busiest_bucket(SESS, bucket_minutes=7)
    with pytest.raises(ValueError):
        bucket_label(1, 7)
    with pytest.raises(ValueError):
        room_report([], bucket_minutes=0)
    with pytest.raises(ValueError):
        heatmap([], bucket_minutes=7)


def test_busiest_bucket_with_size_and_ties():
    assert busiest_bucket(SESS, 30) == (18, 45)             # tie -> smaller index
    assert busiest_bucket(SESS, 60) == (9, 90)
    assert busiest_bucket([], 30) is None
    s = [{"room": "A", "start": 0, "end": 20}, {"room": "A", "start": 120, "end": 150}]
    assert busiest_bucket(s, 120) == (1, 30)
    assert busiest_bucket(s, 60) == (2, 30)


def test_labels_with_bucket_size():
    assert bucket_label(5, 90) == "D0 07:30-09:00"
    assert bucket_label(15, 90) == "D0 22:30-24:00"
    assert bucket_label(16, 90) == "D1 00:00-01:30"
    assert bucket_label(47, 30) == "D0 23:30-24:00"
    assert bucket_label(48, 30) == "D1 00:00-00:30"
    assert bucket_label(0, 1440) == "D0 00:00-24:00"
    assert bucket_label(2, 1440) == "D2 00:00-24:00"
    assert bucket_label(1, 15) == "D0 00:15-00:30"


def test_room_report_with_bucket_size():
    r = room_report(SESS, bucket_minutes=30)
    assert list(r) == ["A", "B"]
    assert r["A"] == {"minutes": 60, "sessions": 1, "buckets": {18: 30, 19: 30}}
    assert r["B"] == {"minutes": 30, "sessions": 1, "buckets": {18: 15, 19: 15}}
    r90 = room_report(SESS, 90)
    assert r90["A"]["buckets"] == {6: 60} and r90["B"]["buckets"] == {6: 30}
    assert room_report([], 30) == {}


def test_heatmap_dense_and_aligned():
    h = heatmap(SESS, 30)
    assert h == {"first": 18, "rooms": {"A": [30, 30], "B": [15, 15]}}
    sess = [{"room": "A", "start": 0, "end": 30}, {"room": "B", "start": 200, "end": 210}]
    h = heatmap(sess, 60)
    assert h == {"first": 0, "rooms": {"A": [30, 0, 0, 0], "B": [0, 0, 0, 10]}}
    h = heatmap(sess, 120)
    assert h == {"first": 0, "rooms": {"A": [30, 0], "B": [0, 10]}}
    assert heatmap([], 30) == {"first": None, "rooms": {}}
