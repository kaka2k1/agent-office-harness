import pytest

from nps import breakdown, by_segment, classify, nps, report


def test_classify():
    assert [classify(s) for s in (0, 6, 7, 8, 9, 10)] == ["detractor", "detractor", "passive", "passive", "promoter", "promoter"]
    for bad in (-1, 11, 7.0, "9", None, True):
        with pytest.raises(ValueError):
            classify(bad)


def test_breakdown_and_nps():
    assert breakdown([10, 9, 8, 3]) == {"promoters": 2, "passives": 1, "detractors": 1, "total": 4}
    assert nps([10, 9, 8, 3]) == 25.0
    assert nps([10, 3, 2]) == -33.3
    assert nps([]) is None


def test_by_segment_and_report():
    rs = [{"segment": "EU", "score": 10}, {"segment": "US", "score": 2}, {"segment": "EU", "score": 8}]
    assert by_segment(rs) == {"EU": 50.0, "US": -100.0}
    assert list(by_segment(rs)) == ["EU", "US"]
    rep = report(rs)
    assert rep["overall"] == 0.0 and rep["n"] == 3 and rep["segments"] == {"EU": 50.0, "US": -100.0}


def test_invalid_raises():
    with pytest.raises(ValueError):
        nps([10, 11])
    with pytest.raises(ValueError):
        report([{"segment": "A", "score": None}])
