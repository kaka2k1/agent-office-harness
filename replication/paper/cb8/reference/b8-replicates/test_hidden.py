import pytest

from replicates import (median, summarize, reject_outliers, qc_flag, blank_correct,
                        limit_of_detection, classify_vs_lod)


def test_median():
    assert median([3, 1, 2]) == 2.0
    assert median([4, 1, 3, 2]) == 2.5
    assert median([5]) == 5.0
    assert median([1.0, 1.0, 9.0, 9.0]) == 5.0
    with pytest.raises(ValueError):
        median([])


def test_summarize_sample_sd():
    s = summarize([2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0])
    assert set(s) == {"n", "mean", "sd", "rsd_pct"}
    assert s["n"] == 8 and s["mean"] == 5.0
    assert s["sd"] == pytest.approx(2.13809, abs=1e-5)
    assert s["rsd_pct"] == pytest.approx(42.7618, abs=1e-3)
    t = summarize([10.0, 12.0])
    assert t["sd"] == pytest.approx(1.414214, abs=1e-6)
    assert t["rsd_pct"] == pytest.approx(12.856487, abs=1e-5)


def test_summarize_degenerate():
    assert summarize([]) == {"n": 0, "mean": None, "sd": None, "rsd_pct": None}
    assert summarize([3.0]) == {"n": 1, "mean": 3.0, "sd": None, "rsd_pct": None}
    z = summarize([-1.0, 1.0])
    assert z["mean"] == 0.0 and z["rsd_pct"] is None
    neg = summarize([-10.0, -12.0])
    assert neg["rsd_pct"] == pytest.approx(12.856487, abs=1e-5)


def test_reject_outliers_even_count():
    data = [10.0, 10.2, 9.8, 10.1, 30.0, 9.9]
    kept, removed = reject_outliers(data)
    assert removed == [30.0]
    assert kept == [10.0, 10.2, 9.8, 10.1, 9.9]


def test_reject_outliers_odd_count_and_order_preserved():
    data = [50.0, 5.1, 5.0, 4.9, 5.2, -40.0, 5.0]
    kept, removed = reject_outliers(data)
    assert removed == [50.0, -40.0]
    assert kept == [5.1, 5.0, 4.9, 5.2, 5.0]


def test_reject_outliers_even_median_matters():
    # median 6.5, deviations 5.5 1.5 1.5 5.5 -> mad 3.5 ; z(1) = -1.06, z(12) = 1.06
    data = [1.0, 5.0, 8.0, 12.0]
    kept, removed = reject_outliers(data, k=1.0)
    assert removed == [1.0, 12.0] and kept == [5.0, 8.0]
    kept2, removed2 = reject_outliers(data, k=1.1)
    assert removed2 == [] and kept2 == data


def test_reject_threshold_strict():
    # median 0, |x| = 1,1,0,2,... craft z exactly == k via k = z
    data = [0.0, 1.0, -1.0, 2.0, -2.0]
    # med 0, deviations 0,1,1,2,2 -> mad 1; z(2) = 1.349
    kept, removed = reject_outliers(data, k=1.349)
    assert removed == []
    kept, removed = reject_outliers(data, k=1.3489)
    assert removed == [2.0, -2.0]


def test_reject_small_or_zero_mad():
    assert reject_outliers([1.0, 100.0]) == ([1.0, 100.0], [])
    assert reject_outliers([]) == ([], [])
    kept, removed = reject_outliers([5.0, 5.0, 5.0, 5.0, 99.0])
    assert kept == [5.0, 5.0, 5.0, 5.0, 99.0] and removed == []
    src = [7.0, 7.0, 7.0]
    kept, _ = reject_outliers(src)
    assert kept == src and kept is not src


def test_qc_flag_basic():
    assert qc_flag([10.0, 10.1, 9.9, 10.05]) == "pass"
    assert qc_flag([10.0, 12.0, 8.0, 11.0]) == "imprecise"
    assert qc_flag([10.0, 10.1]) == "insufficient"
    assert qc_flag([10.0, 10.1, 9.9], min_n=4) == "insufficient"


def test_qc_flag_outlier_removed_before_rsd():
    data = [10.0, 10.2, 9.8, 10.1, 30.0, 9.9]
    assert qc_flag(data) == "pass"
    assert qc_flag(data, min_n=6) == "insufficient"


def test_qc_flag_rsd_equal_to_threshold_passes():
    # mean 10, sd 1 -> rsd exactly 10.0 (n=3: 9, 10, 11)
    assert summarize([9.0, 10.0, 11.0])["rsd_pct"] == 10.0
    assert qc_flag([9.0, 10.0, 11.0], max_rsd_pct=10.0) == "pass"
    assert qc_flag([9.0, 10.0, 11.0], max_rsd_pct=9.99) == "imprecise"
    assert qc_flag([-1.0, 0.0, 1.0], max_rsd_pct=1.0) == "pass"


def test_blank_correct_clips_negative():
    assert blank_correct([1.0, 0.5, 0.2, 3.0], [0.4, 0.6]) == [0.5, 0.0, 0.0, 2.5]
    assert blank_correct([0.5], [0.5]) == [0.0]
    assert blank_correct([], [1.0]) == []
    with pytest.raises(ValueError):
        blank_correct([1.0], [])


def test_lod_and_classify():
    assert limit_of_detection([0.1, 0.3, 0.2], 0.5) == pytest.approx(0.6, abs=1e-6)
    assert limit_of_detection([1.0, 3.0], -2.0) == pytest.approx(3 * 1.414214 / 2, abs=1e-5)
    for args in (([1.0], 1.0), ([1.0, 2.0], 0)):
        with pytest.raises(ValueError):
            limit_of_detection(*args)
    assert classify_vs_lod([0.1, 0.6, 0.59, 2.0], 0.6) == ["<LOD", 0.6, "<LOD", 2.0]
    assert classify_vs_lod([], 1.0) == []
