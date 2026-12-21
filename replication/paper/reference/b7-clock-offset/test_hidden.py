import pytest

from clockoffset import best_offset, correct, drift_ppm, is_valid, median, offset_delay

A = pytest.approx


def test_offset_delay_formula():
    # device is 100 s behind the server, one-way latency 0.05 s, server takes 0.2 s
    t0 = 1000.0
    t1 = t0 + 100 + 0.05
    t2 = t1 + 0.2
    t3 = t0 + 0.05 + 0.2 + 0.05
    off, delay = offset_delay(t0, t1, t2, t3)
    assert off == A(100.0)
    assert delay == A(0.1)


def test_offset_delay_integers_and_negative_offset():
    assert offset_delay(10, 15, 16, 12) == (4.5, 1)
    assert offset_delay(10, 5, 6, 12) == (-5.5, 1)
    assert offset_delay(0, 0, 0, 0) == (0.0, 0)


def test_delay_excludes_server_processing_time():
    off, delay = offset_delay(0, 10, 20, 12)     # 10 s spent on the server
    assert delay == 2
    assert off == A(9.0)


def test_is_valid():
    assert is_valid((0, 1, 2, 3))
    assert is_valid((5, 5, 5, 5))              # zero delay is valid
    assert is_valid([0.0, 10.0, 10.5, 1.0])
    assert not is_valid((10, 1, 2, 5))         # t3 < t0
    assert not is_valid((0, 10, 5, 20))        # t2 < t1
    assert not is_valid((0, 1, 5, 3))          # negative delay: server time exceeds round trip
    assert not is_valid((0, 1, 2))
    assert not is_valid((0, 1, 2, 3, 4))
    assert not is_valid(None)
    assert not is_valid((0, 1, "2", 3))
    assert not is_valid(5)


def test_median():
    assert median([]) is None
    assert median([3]) == 3.0
    assert median([5, 1, 3]) == 3.0
    assert median([4, 1, 3, 2]) == 2.5
    assert median([1.0, 2.0]) == 1.5
    data = [9, 1, 5, 3]
    assert median(data) == 4.0
    assert data == [9, 1, 5, 3]


def sample(offset, delay, t0=0.0, server=0.0):
    """Build a consistent sample with the given true offset, round-trip delay and server time."""
    t1 = t0 + offset + delay / 2
    t2 = t1 + server
    t3 = t0 + delay + server
    return (t0, t1, t2, t3)


def test_best_offset_prefers_low_delay():
    good = [sample(5.0, 0.02), sample(5.01, 0.03), sample(4.99, 0.04), sample(5.0, 0.05)]
    noisy = [sample(9.0, 1.5), sample(1.0, 2.0)]
    assert best_offset(noisy + good) == A(5.0, abs=0.02)
    assert best_offset(noisy + good, n_best=1) == A(5.0)
    assert best_offset(noisy + good, n_best=2) == A(5.005, abs=1e-6)


def test_best_offset_uses_n_best_then_median_even_count():
    samples = [sample(10.0, 0.1), sample(20.0, 0.2), sample(30.0, 0.3), sample(40.0, 0.4), sample(100.0, 0.5)]
    # four lowest delays: offsets 10, 20, 30, 40 -> median (20 + 30) / 2
    assert best_offset(samples) == A(25.0)
    assert best_offset(samples, n_best=3) == A(20.0)
    assert best_offset(samples, n_best=5) == A(30.0)
    assert best_offset(samples, n_best=50) == A(30.0)


def test_best_offset_delay_ties_keep_input_order():
    samples = [sample(1.0, 0.5), sample(2.0, 0.5), sample(3.0, 0.5), sample(4.0, 0.1)]
    assert best_offset(samples, n_best=1) == A(4.0)
    # n_best=2 -> delay 0.1 (offset 4.0) and the FIRST of the tied delay-0.5 samples (offset 1.0)
    assert best_offset(samples, n_best=2) == A(2.5)
    assert best_offset(samples, n_best=3) == A(2.0)


def test_best_offset_server_time_matters_for_ranking():
    # sample a: tiny round trip but huge server time -> after subtracting it the delay is 0.2
    a = sample(7.0, 0.2, server=50.0)
    b = sample(8.0, 0.1, server=0.0)
    c = sample(9.0, 0.3, server=0.0)
    assert offset_delay(*a)[1] == A(0.2)
    assert best_offset([a, b, c], n_best=1) == A(8.0)
    assert best_offset([a, b, c], n_best=2) == A(7.5)


def test_best_offset_skips_invalid_and_empty():
    assert best_offset([]) is None
    assert best_offset([(10, 1, 2, 5), (0, 1, 5, 3), None, (0, 1, 2)]) is None
    mixed = [(10, 1, 2, 5), sample(3.0, 0.2), (0, 1, 5, 3)]
    assert best_offset(mixed) == A(3.0)
    with pytest.raises(ValueError):
        best_offset([sample(1.0, 0.1)], n_best=0)
    with pytest.raises(ValueError):
        best_offset([], n_best=-1)


def test_drift_ppm():
    pts = [(0, 0.0), (100, 0.001), (200, 0.002), (300, 0.003)]
    assert drift_ppm(pts) == A(10.0)
    assert drift_ppm([(0, 5.0), (10, 5.0), (20, 5.0)]) == A(0.0)
    assert drift_ppm([(0, 1.0), (50, 0.9995)]) == A(-10.0)
    noisy = [(0, 0.0), (10, 0.0002), (20, 0.0001), (30, 0.0004)]
    # slope computed by least squares: sxy / sxx
    assert drift_ppm(noisy) == A(11.0, rel=1e-9)
    assert drift_ppm([]) is None
    assert drift_ppm([(1, 2)]) is None
    assert drift_ppm([(5, 1), (5, 2), (5, 3)]) is None


def test_correct():
    samples = [sample(2.0, 0.1), sample(2.0, 0.2), (9, 1, 2, 3)]
    out = correct([100.0, 101.5], samples)
    assert out == [A(102.0), A(103.5)]
    assert correct([], samples) == []
    with pytest.raises(ValueError):
        correct([1.0], [(5, 1, 2, 3)])
    with pytest.raises(ValueError):
        correct([1.0], [])
