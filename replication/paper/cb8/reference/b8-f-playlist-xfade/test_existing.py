import pytest

import playlist as m


def mk():
    return [m.Track("A", "X", 180), m.Track("B", "Y", 200), m.Track("C", "X", 240)]


def test_track_validation():
    with pytest.raises(ValueError):
        m.Track("a", "b", 0)
    with pytest.raises(ValueError):
        m.Track("a", "b", 3.5)


def test_fmt_time():
    assert m.fmt_time(0) == "0:00"
    assert m.fmt_time(65) == "1:05"
    assert m.fmt_time(3600) == "1:00:00"
    assert m.fmt_time(3725) == "1:02:05"


def test_totals_and_starts():
    ts = mk()
    assert m.total_duration(ts) == 620
    assert m.start_times(ts) == [0, 180, 380]
    assert m.total_duration([]) == 0


def test_track_at():
    ts = mk()
    assert m.track_at(ts, 0) == 0
    assert m.track_at(ts, 179) == 0
    assert m.track_at(ts, 180) == 1
    assert m.track_at(ts, 619) == 2
    assert m.track_at(ts, 620) is None
    assert m.track_at(ts, -1) is None


def test_artist_seconds_and_summary():
    ts = mk()
    assert m.artist_seconds(ts) == {"X": 420, "Y": 200}
    assert m.summary(ts) == ["01 0:00 A - X", "02 3:00 B - Y", "03 6:20 C - X", "Total 10:20"]
