import pytest

from nps import breakdown, by_segment, nps, report

R = [
    {"segment": "EU", "score": 10}, {"segment": "EU", "score": 9}, {"segment": "EU", "score": 3},
    {"segment": "US", "score": 8}, {"segment": "US", "score": None}, {"segment": "US", "score": 11},
    {"segment": "US", "score": 10},
    {"segment": "APAC", "score": "x"},
    {"segment": "test", "score": 0},
]


def test_default_still_raises_on_invalid():
    for bad in ([10, None], [True], [7.5]):
        with pytest.raises(ValueError):
            nps(bad)
        with pytest.raises(ValueError):
            breakdown(bad, False)
    with pytest.raises(ValueError):
        by_segment(R)
    with pytest.raises(ValueError):
        report(R)


def test_ignore_invalid_breakdown_and_nps():
    assert breakdown([10, None, 8, "7", 11, 2], ignore_invalid=True) == {
        "promoters": 1, "passives": 1, "detractors": 1, "total": 3}
    assert nps([10, None, 9, 4], True) == 33.3
    assert nps([None, 12], True) is None
    assert nps([], True) is None


def test_by_segment_ignore_invalid():
    seg = by_segment(R, ignore_invalid=True)
    assert seg == {"EU": 33.3, "US": 50.0, "APAC": None, "test": -100.0}
    assert list(seg) == ["EU", "US", "APAC", "test"]


def test_exclude_removes_segment_everywhere():
    seg = by_segment(R, True, 0, ("test",))
    assert seg == {"EU": 33.3, "US": 50.0, "APAC": None}
    rep = report(R, True, 0, exclude=["test"])
    assert rep["overall"] == 40.0 and rep["n"] == 5 and rep["skipped"] == 3
    assert rep["segments"] == seg


def test_excluded_invalid_scores_do_not_raise():
    rs = [{"segment": "bad", "score": "oops"}, {"segment": "ok", "score": 10}]
    rep = report(rs, exclude={"bad"})
    assert rep == {"overall": 100.0, "segments": {"ok": 100.0}, "n": 1, "skipped": 0}
    assert by_segment(rs, exclude=("bad",)) == {"ok": 100.0}


def test_min_responses_counts_valid_scores():
    seg = by_segment(R, ignore_invalid=True, min_responses=3, exclude=("test",))
    assert seg == {"EU": 33.3, "US": None, "APAC": None}
    seg2 = by_segment(R, True, 2, ("test",))
    assert seg2 == {"EU": 33.3, "US": 50.0, "APAC": None}


def test_min_responses_threshold_is_inclusive_and_overall():
    rep = report(R, True, 5, ("test",))
    assert rep["overall"] == 40.0
    rep = report(R, True, 6, ("test",))
    assert rep["overall"] is None and rep["n"] == 5
    assert rep["segments"] == {"EU": None, "US": None, "APAC": None}


def test_report_old_keys_and_skipped_zero():
    rs = [{"segment": "A", "score": 9}, {"segment": "B", "score": 5}, {"segment": "A", "score": 7}]
    rep = report(rs)
    assert rep["overall"] == 0.0 and rep["n"] == 3 and rep["skipped"] == 0
    assert rep["segments"] == {"A": 50.0, "B": -100.0}
    assert report(rs, True) == rep


def test_all_invalid_segment_listed_with_none():
    rep = report([{"segment": "Z", "score": None}], ignore_invalid=True)
    assert rep == {"overall": None, "segments": {"Z": None}, "n": 0, "skipped": 1}


def test_negative_min_responses_raises():
    with pytest.raises(ValueError):
        by_segment(R, True, -1)
    with pytest.raises(ValueError):
        report(R, True, -1)
