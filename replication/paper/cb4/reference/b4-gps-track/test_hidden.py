import pytest

from gps_track import clean_points, haversine_m, segment_stats, split_segments, summarize

D = 111194.9266  # metres per degree of longitude at the equator


def line(n, t0=0, dt=10, step=0.0004, lon0=0.0):
    return [(0.0, lon0 + i * step, t0 + i * dt) for i in range(n)]


def test_haversine_basic():
    assert haversine_m(0, 0, 0, 1) == pytest.approx(D, abs=0.5)
    assert haversine_m(10, 20, 10, 20) == 0.0
    assert haversine_m(0, 0, 1, 0) == pytest.approx(D, abs=0.5)
    assert haversine_m(0, 0, 0, 180) == pytest.approx(D * 180, abs=5)


def test_clean_drops_invalid_coordinates():
    pts = [(91, 0, 1), (0, 181, 2), (-90, -180, 3), (90, 180, 4), (0, 0, 5)]
    assert clean_points(pts) == [(-90, -180, 3), (90, 180, 4), (0, 0, 5)]


def test_clean_drops_duplicate_and_backwards_time():
    pts = [(0, 0, 1), (0, 0.1, 1), (0, 0.2, 2), (0, 0.3, 1.5), (0, 0.4, 3)]
    assert clean_points(pts) == [(0, 0, 1), (0, 0.2, 2), (0, 0.4, 3)]


def test_clean_reference_is_last_kept_point():
    pts = [(0, 0, 10), (0, 1, 5), (0, 2, 7), (0, 3, 11)]
    assert clean_points(pts) == [(0, 0, 10), (0, 3, 11)]


def test_clean_returns_new_list():
    pts = [(0, 0, 1)]
    out = clean_points(pts)
    assert out == pts and out is not pts
    assert clean_points([]) == []


def test_split_on_time_gap_strict():
    pts = [(0, 0.0, 0), (0, 0.0004, 10), (0, 0.0008, 20), (0, 0.0012, 40)]
    assert len(split_segments(pts, 20, 1000)) == 1       # gap exactly 20 -> no split
    assert [len(s) for s in split_segments(pts, 19, 1000)] == [3, 1]
    assert [len(s) for s in split_segments(pts, 9, 1000)] == [1, 1, 1, 1]


def test_split_on_jump_strict():
    pts = [(0, 0.0, 0), (0, 0.001, 1), (0, 0.003, 2)]  # jumps ~111.2 m and ~222.4 m
    assert [len(s) for s in split_segments(pts, 100, 200)] == [2, 1]
    assert [len(s) for s in split_segments(pts, 100, 300)] == [3]
    assert split_segments([], 10, 10) == []


def test_segment_stats_values():
    seg = [(0, 0.0, 0), (0, 0.001, 10), (0, 0.002, 20)]
    st = segment_stats(seg)
    assert set(st) == {"distance_m", "duration_s", "avg_speed_kmh"}
    assert st["distance_m"] == 222.4
    assert st["duration_s"] == 20
    assert st["avg_speed_kmh"] == 40.03


def test_segment_stats_single_point():
    st = segment_stats([(5, 5, 100)])
    assert st == {"distance_m": 0.0, "duration_s": 0, "avg_speed_kmh": 0.0}


def test_summarize_filters_short_segments_and_counts_dropped():
    pts = line(4) + [(0, 5.0, 1000)] + line(3, t0=2000, lon0=1.0)
    pts += [(95, 0, 2500), (0, 0, 3001)]
    r = summarize(pts, 60, 5000)
    assert len(r["segments"]) == 2
    assert [s["duration_s"] for s in r["segments"]] == [30, 20]
    # lone point (t=1000), invalid latitude, trailing lone point
    assert r["dropped_points"] == 3


def test_summarize_total_is_rounded_once():
    pts = []
    for k in range(3):
        pts += line(2, t0=k * 1000, lon0=k * 1.0)
    r = summarize(pts, 100, 5000)
    assert [s["distance_m"] for s in r["segments"]] == [44.5, 44.5, 44.5]
    assert r["total_distance_m"] == 133.4
    assert r["dropped_points"] == 0


def test_summarize_min_points_parameter():
    pts = line(2) + line(5, t0=1000, lon0=2.0)
    assert len(summarize(pts, 100, 5000)["segments"]) == 2
    r = summarize(pts, 100, 5000, min_points=3)
    assert len(r["segments"]) == 1 and r["dropped_points"] == 2
    assert summarize([], 10, 10) == {"segments": [], "total_distance_m": 0.0, "dropped_points": 0}
