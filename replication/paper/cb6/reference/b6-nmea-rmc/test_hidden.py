import pytest

from nmea import checksum, parse_many, parse_rmc, to_degrees, verify


def mk(body, lower=False):
    c = 0
    for ch in body:
        c ^= ord(ch)
    cs = "%02X" % c
    return "$%s*%s" % (body, cs.lower() if lower else cs)


CLASSIC = "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A"


def test_checksum_known():
    assert checksum("GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W") == "6A"
    assert checksum("") == "00"
    assert checksum("A") == "41"
    assert checksum("\x01") == "01"


def test_verify_valid_and_whitespace():
    assert verify(CLASSIC) is True
    assert verify("  " + CLASSIC + "\r\n") is True


def test_verify_lowercase_hex_accepted():
    body = "GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W"
    s = mk(body, lower=True)
    assert s.endswith("*6a")
    assert verify(s) is True


@pytest.mark.parametrize("s", [
    "GPRMC,1,2*00",
    "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W",
    "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6B",
    "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6",
    "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6AA",
    "",
])
def test_verify_invalid(s):
    assert verify(s) is False


@pytest.mark.parametrize("v,h,exp", [
    ("4807.038", "N", 48.1173),
    ("4807.038", "S", -48.1173),
    ("01131.000", "E", 11.516667),
    ("01131.000", "W", -11.516667),
    ("0000.600", "N", 0.01),
    ("0000.600", "W", -0.01),
    ("00030.000", "W", -0.5),
])
def test_to_degrees(v, h, exp):
    assert to_degrees(v, h) == pytest.approx(exp, abs=1e-6)


def test_to_degrees_empty():
    assert to_degrees("", "N") is None


def test_parse_classic():
    r = parse_rmc(CLASSIC)
    assert r == {"time": "12:35:19", "date": "2094-03-23", "lat": 48.1173, "lon": 11.516667,
                 "speed_kmh": 41.48, "course": 84.4}


def test_parse_western_southern_hemisphere():
    s = mk("GNRMC,010203.50,A,3351.500,S,15112.250,W,10.0,,010125,,")
    r = parse_rmc(s)
    assert r["lat"] == pytest.approx(-33.858333, abs=1e-6)
    assert r["lon"] == pytest.approx(-151.204167, abs=1e-6)
    assert r["time"] == "01:02:03"
    assert r["date"] == "2025-01-01"
    assert r["course"] is None
    assert r["speed_kmh"] == 18.52


def test_void_status_rejected():
    assert parse_rmc(mk("GPRMC,123519,V,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W")) is None


def test_other_sentence_and_bad_checksum_rejected():
    assert parse_rmc(mk("GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,")) is None
    assert parse_rmc(CLASSIC[:-2] + "00") is None
    assert parse_rmc(mk("GPRMC,123519,A,4807.038")) is None


def test_lowercase_checksum_sentence_parses():
    s = mk("GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W", lower=True)
    assert parse_rmc(s)["lon"] == pytest.approx(11.516667, abs=1e-6)


def test_parse_many_skips_and_keeps_order():
    a = mk("GPRMC,000001,A,0000.600,N,00000.600,W,0.0,0.0,010100,,")
    b = mk("GPRMC,000002,V,0000.600,N,00000.600,W,0.0,0.0,010100,,")
    c = mk("GPRMC,000003,A,0001.200,S,00000.600,E,1.0,5.0,020100,,")
    out = parse_many([a, "junk", b, c])
    assert [r["time"] for r in out] == ["00:00:01", "00:00:03"]
    assert out[0]["lon"] == pytest.approx(-0.01, abs=1e-6)
    assert out[1]["lat"] == pytest.approx(-0.02, abs=1e-6)
