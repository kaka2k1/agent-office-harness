import pytest

from deadband import DeadbandReporter, compress, reconstruct, max_error


def test_first_sample_always_reported():
    r = DeadbandReporter(5)
    assert r.offer(0, 100) is True
    assert r.reported == [(0, 100)]


def test_threshold_is_inclusive():
    r = DeadbandReporter(1.0)
    assert r.offer(0, 10.0) is True
    assert r.offer(1, 10.5) is False
    assert r.offer(2, 10.0) is False
    assert r.offer(3, 11.0) is True
    assert r.offer(4, 10.0) is True
    assert r.reported == [(0, 10.0), (3, 11.0), (4, 10.0)]


def test_compared_with_last_reported_not_last_offered():
    out = compress([(0, 10.0), (1, 10.4), (2, 10.8), (3, 11.0), (4, 11.4)], 1.0)
    assert out == [(0, 10.0), (3, 11.0)]
    slow_drift = [(t, 10 + 0.3 * t) for t in range(0, 10)]
    out2 = compress(slow_drift, 1.0)
    assert [t for t, _ in out2] == [0, 4, 8]


def test_zero_deadband_reports_every_sample():
    out = compress([(0, 5), (1, 5), (2, 5)], 0)
    assert len(out) == 3


def test_min_interval_blocks_but_keeps_reference_value():
    r = DeadbandReporter(1, min_interval_s=10)
    assert r.offer(0, 0) is True
    assert r.offer(5, 50) is False
    assert r.offer(9, 50) is False
    assert r.offer(10, 50) is True
    assert r.offer(15, 0) is False
    assert r.offer(20, 0) is True
    assert r.reported == [(0, 0), (10, 50), (20, 0)]


def test_heartbeat_forces_report_and_overrides_min_interval():
    r = DeadbandReporter(100, heartbeat_s=60, min_interval_s=120)
    assert r.offer(0, 1) is True
    assert r.offer(59, 1) is False
    assert r.offer(60, 1) is True
    assert r.offer(119, 1) is False
    assert r.offer(120, 1) is True
    assert r.reported == [(0, 1), (60, 1), (120, 1)]


def test_heartbeat_measured_from_last_report():
    out = compress([(0, 1), (10, 1), (59, 1), (60, 1), (100, 1), (119, 1)], 5, heartbeat_s=60)
    assert out == [(0, 1), (60, 1)]


def test_backwards_timestamp_rejected_and_state_kept():
    r = DeadbandReporter(1)
    r.offer(10, 0)
    with pytest.raises(ValueError):
        r.offer(9, 100)
    assert r.reported == [(10, 0)]
    assert r.offer(10, 5) is True
    assert r.offer(11, 5) is False


def test_constructor_validation():
    for kwargs in ({"deadband": -1}, {"deadband": 1, "min_interval_s": -1}, {"deadband": 1, "heartbeat_s": 0}):
        with pytest.raises(ValueError):
            DeadbandReporter(**kwargs)


def test_reconstruct_step_hold():
    rep = [(10, 1.0), (20, 2.0), (30, 3.0)]
    assert reconstruct(rep, [5, 10, 15, 20, 29, 30, 99]) == [None, 1.0, 1.0, 2.0, 2.0, 3.0, 3.0]
    assert reconstruct(rep, [30, 5, 20]) == [3.0, None, 2.0]
    assert reconstruct([], [1, 2]) == [None, None]


def test_max_error():
    samples = [(0, 10), (1, 10.5), (2, 10.9), (3, 12), (4, 11.5)]
    rep = compress(samples, 1.0)
    assert rep == [(0, 10), (3, 12)]
    assert max_error(samples, rep) == pytest.approx(0.9)
    assert max_error([], []) == 0
    assert max_error([(0, 5)], []) == 0
    assert max_error([(0, 5), (1, 7)], [(1, 6)]) == 1


def test_compress_does_not_depend_on_extra_state():
    s = [(0, 0), (1, 3), (2, 3.5), (3, 7)]
    assert compress(s, 2) == compress(s, 2) == [(0, 0), (1, 3), (3, 7)]
