import pytest

import playlist as m
from playlist import Track


def mk():
    return [Track("A", "X", 180), Track("B", "Y", 200), Track("C", "X", 240)]


def test_default_is_unchanged():
    ts = mk()
    assert m.total_duration(ts) == 620
    assert m.start_times(ts) == [0, 180, 380]
    assert m.track_at(ts, 200) == 1
    assert m.total_duration(ts, 0) == 620
    assert m.start_times(ts, crossfade=0) == [0, 180, 380]


def test_crossfade_total_and_starts():
    ts = mk()
    assert m.total_duration(ts, 10) == 600
    assert m.start_times(ts, 10) == [0, 170, 360]
    assert m.total_duration(ts, crossfade=30) == 560
    assert m.start_times(ts, crossfade=30) == [0, 150, 320]


def test_single_and_empty_playlist_have_no_overlap():
    one = [Track("A", "X", 100)]
    assert m.total_duration(one, 40) == 100
    assert m.start_times(one, 40) == [0]
    assert m.total_duration([], 5) == 0
    assert m.start_times([], 5) == []
    assert m.track_at([], 0, 5) is None
    assert m.summary([], 5) == ["Total 0:00"]


def test_overlap_capped_by_short_track():
    ts = [Track("A", "X", 200), Track("S", "X", 5), Track("C", "X", 200)]
    # overlaps are min(10, 200, 5) = 5 and min(10, 5, 200) = 5
    assert m.start_times(ts, 10) == [0, 195, 195]
    assert m.total_duration(ts, 10) == 395


def test_overlap_capped_by_either_neighbour():
    ts = [Track("S", "X", 8), Track("L", "X", 100), Track("T", "X", 6)]
    # overlaps: min(20, 8, 100) = 8 ; min(20, 100, 6) = 6
    assert m.start_times(ts, 20) == [0, 0, 94]
    assert m.total_duration(ts, 20) == 100


def test_track_at_overlap_prefers_incoming_track():
    ts = mk()
    cf = 10
    assert m.track_at(ts, 0, cf) == 0
    assert m.track_at(ts, 169, cf) == 0
    assert m.track_at(ts, 170, cf) == 1
    assert m.track_at(ts, 179, cf) == 1
    assert m.track_at(ts, 180, cf) == 1
    assert m.track_at(ts, 359, cf) == 1
    assert m.track_at(ts, 360, cf) == 2
    assert m.track_at(ts, 599, cf) == 2
    assert m.track_at(ts, 600, cf) is None
    assert m.track_at(ts, -1, cf) is None
    assert m.track_at(ts, 170, crossfade=cf) == 1


def test_track_at_with_capped_overlap_uses_highest_index():
    ts = [Track("A", "X", 200), Track("S", "X", 5), Track("C", "X", 200)]
    assert m.track_at(ts, 194, 10) == 0
    assert m.track_at(ts, 195, 10) == 2
    assert m.track_at(ts, 394, 10) == 2
    assert m.track_at(ts, 395, 10) is None


def test_summary_with_crossfade():
    ts = mk()
    assert m.summary(ts, 10) == ["01 0:00 A - X", "02 2:50 B - Y", "03 6:00 C - X", "Total 10:00"]
    assert m.summary(ts, crossfade=0) == m.summary(ts)
    long = [Track("P", "Q", 3600), Track("R", "Q", 3600)]
    assert m.summary(long, 60) == ["01 0:00 P - Q", "02 59:00 R - Q", "Total 1:59:00"]


def test_negative_crossfade_is_error_everywhere():
    ts = mk()
    for fn in (m.total_duration, m.start_times, m.summary):
        with pytest.raises(ValueError):
            fn(ts, -1)
    with pytest.raises(ValueError):
        m.track_at(ts, 10, -1)
    with pytest.raises(ValueError):
        m.total_duration([], -5)


def test_artist_seconds_ignores_crossfade():
    assert m.artist_seconds(mk()) == {"X": 420, "Y": 200}
