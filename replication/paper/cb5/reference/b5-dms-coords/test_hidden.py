import pytest

from geo import parse_dms, to_dms, normalize_lon


def test_parse_symbols_and_spaces():
    exp = 10 + 45 / 60 + 30.5 / 3600
    assert parse_dms("10°45'30.5\"N") == pytest.approx(exp, abs=1e-9)
    assert parse_dms("10 45 30.5 N") == pytest.approx(exp, abs=1e-9)
    assert parse_dms("10° 45′ 30.5″ n") == pytest.approx(exp, abs=1e-9)
    assert parse_dms("10.5") == pytest.approx(10.5)
    assert parse_dms("10 30") == pytest.approx(10.5)
    assert parse_dms("  7°  ") == pytest.approx(7.0)


def test_parse_south_and_west_are_negative():
    assert parse_dms("10.5°S") == pytest.approx(-10.5)
    assert parse_dms("73°59'W") == pytest.approx(-(73 + 59 / 60))
    assert parse_dms("73 59 0 w", kind="lon") == pytest.approx(-(73 + 59 / 60))
    assert parse_dms("10 45 30 S", kind="lat") == pytest.approx(-(10 + 45 / 60 + 30 / 3600))
    assert parse_dms("10 E") == pytest.approx(10.0)


def test_parse_minus_sign():
    assert parse_dms("-10°45'") == pytest.approx(-10.75)
    assert parse_dms("-0 30") == pytest.approx(-0.5)
    assert parse_dms("-10.5") == pytest.approx(-10.5)


def test_parse_minus_with_south_west_is_error():
    for s in ("-10 30 S", "-73 W", "-1 1 1 s"):
        with pytest.raises(ValueError):
            parse_dms(s)
    assert parse_dms("-10 30 N") == pytest.approx(-10.5)


def test_parse_component_ranges():
    for s in ("10 60", "10 61 5", "10 30 60", "10 30 61"):
        with pytest.raises(ValueError):
            parse_dms(s)
    assert parse_dms("10 59 59.999") == pytest.approx(10 + 59 / 60 + 59.999 / 3600)


def test_parse_only_last_component_fractional():
    with pytest.raises(ValueError):
        parse_dms("10.5 30")
    with pytest.raises(ValueError):
        parse_dms("10 30.5 20")
    assert parse_dms("10 30.5") == pytest.approx(10 + 30.5 / 60)


@pytest.mark.parametrize("bad", ["", "   ", "abc", "N", "10 30 20 10", "10 x", "10 -30"])
def test_parse_rejects_garbage(bad):
    with pytest.raises(ValueError):
        parse_dms(bad)


def test_parse_kind_checks():
    assert parse_dms("90", kind="lat") == pytest.approx(90.0)
    assert parse_dms("180 0 0 W", kind="lon") == pytest.approx(-180.0)
    assert parse_dms("179 59 59.9 E", kind="lon") == pytest.approx(179 + 59 / 60 + 59.9 / 3600)
    for s, k in (("90 30", "lat"), ("91", "lat"), ("181", "lon"), ("10 E", "lat"), ("10 N", "lon"), ("1", "alt")):
        with pytest.raises(ValueError):
            parse_dms(s, kind=k)
    assert parse_dms("100") == pytest.approx(100.0)


def test_to_dms_basic():
    assert to_dms(10.75, "lat") == "10°45'00.0\"N"
    assert to_dms(-73.9857, "lon", 2) == "73°59'08.52\"W"
    assert to_dms(0, "lon") == "0°00'00.0\"E"
    assert to_dms(10.5, "lat", 0) == "10°30'00\"N"
    assert to_dms(-33.8688, "lat", 3) == "33°52'07.680\"S"
    assert to_dms(180, "lon", 1) == "180°00'00.0\"E"


def test_to_dms_carries_when_seconds_round_up():
    assert to_dms(59.99999, "lat", 1) == "60°00'00.0\"N"
    assert to_dms(10.99999, "lat", 0) == "11°00'00\"N"
    assert to_dms(-1.999999, "lon", 2) == "2°00'00.00\"W"
    assert to_dms(1 + 59 / 60 + 59.96 / 3600, "lat", 1) == "2°00'00.0\"N"


def test_to_dms_hemisphere_follows_sign_of_value():
    assert to_dms(-0.00001, "lat", 1) == "0°00'00.0\"S"
    assert to_dms(0.0, "lat") == "0°00'00.0\"N"
    assert to_dms(-5, "lat", 0) == "5°00'00\"S"
    assert to_dms(-5, "lon", 0) == "5°00'00\"W"


def test_to_dms_validation():
    for args in ((91, "lat"), (-90.5, "lat"), (181, "lon"), (1, "alt")):
        with pytest.raises(ValueError):
            to_dms(*args)
    with pytest.raises(ValueError):
        to_dms(1, "lat", -1)


def test_roundtrip():
    for v, k in ((10.758472, "lat"), (-73.9857, "lon"), (51.5007, "lat"), (-0.1276, "lon")):
        assert parse_dms(to_dms(v, k, 2), kind=k) == pytest.approx(v, abs=1e-5)


def test_normalize_lon():
    assert normalize_lon(0) == 0
    assert normalize_lon(179.5) == 179.5
    assert normalize_lon(180) == -180
    assert normalize_lon(-180) == -180
    assert normalize_lon(190) == -170
    assert normalize_lon(-190) == 170
    assert normalize_lon(540) == -180
    assert normalize_lon(360) == 0
    assert normalize_lon(-360) == 0
    assert normalize_lon(-0.5) == -0.5
