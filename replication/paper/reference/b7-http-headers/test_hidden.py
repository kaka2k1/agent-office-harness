import pytest

from httphead import accept_encodings, content_length, get, keep_alive, parse_head

BASIC = "GET /api/v1/status?x=1 HTTP/1.1\r\nHost: sensor.local\r\nX-Id:  42  \r\nEmpty:\r\n\r\nBODY: ignored\r\n"


def test_basic_request():
    r = parse_head(BASIC)
    assert r["method"] == "GET"
    assert r["target"] == "/api/v1/status?x=1"
    assert r["version"] == (1, 1)
    assert r["headers"] == [("Host", "sensor.local"), ("X-Id", "42"), ("Empty", "")]


def test_bare_lf_bytes_and_no_blank_line():
    r = parse_head(b"POST /up HTTP/1.0\nContent-Length: 3\nX: y")
    assert r["method"] == "POST" and r["version"] == (1, 0)
    assert r["headers"] == [("Content-Length", "3"), ("X", "y")]
    assert parse_head("HEAD / HTTP/2.0\r\n\r\n")["headers"] == []
    assert parse_head("GET / HTTP/1.1\nA: 1\n\nB: 2\n")["headers"] == [("A", "1")]


def test_header_name_case_kept_and_colon_in_value():
    r = parse_head("GET / HTTP/1.1\r\nx-Forwarded-FOR: 10.0.0.1\r\nDate: Mon, 01 Jan 2024 10:00:00 GMT\r\n")
    assert r["headers"] == [("x-Forwarded-FOR", "10.0.0.1"), ("Date", "Mon, 01 Jan 2024 10:00:00 GMT")]


def test_folded_continuation_lines():
    r = parse_head("GET / HTTP/1.1\r\nX-Long: part one\r\n  part two\r\n\tpart three  \r\nNext: v\r\n\r\n")
    assert r["headers"] == [("X-Long", "part one part two part three"), ("Next", "v")]
    r2 = parse_head("GET / HTTP/1.1\r\nA:\r\n  value\r\n \r\n more\r\n")
    assert r2["headers"] == [("A", "value more")]


@pytest.mark.parametrize("line", ["Host : a", "Host\t: a", "Ho st: a", ": a", "NoColonHere", "Bad(Name): x"])
def test_whitespace_before_colon_and_bad_names_rejected(line):
    with pytest.raises(ValueError):
        parse_head("GET / HTTP/1.1\r\n" + line + "\r\n")


def test_continuation_before_header_rejected():
    with pytest.raises(ValueError):
        parse_head("GET / HTTP/1.1\r\n  folded: nope\r\n")


@pytest.mark.parametrize("head", [
    "", "\r\n", "GET /\r\n", "GET / HTTP/1.1 extra\r\n", "GET  / HTTP/1.1\r\n", "get / HTTP/1.1\r\n",
    "GET / HTTP/1\r\n", "GET / HTTP/1.10\r\n", "GET / http/1.1\r\n", "G3T / HTTP/1.1\r\n", " GET / HTTP/1.1\r\n",
])
def test_bad_request_lines(head):
    with pytest.raises(ValueError):
        parse_head(head)


def test_get_case_insensitive_and_combined():
    h = [("Accept", "a"), ("accept", "b"), ("ACCEPT", "c"), ("X-One", "1")]
    assert get(h, "accept") == "a, b, c"
    assert get(h, "X-ONE") == "1"
    assert get(h, "missing") is None
    assert get([], "x") is None


def test_get_cookie_uses_semicolon():
    h = [("Cookie", "a=1"), ("Host", "h"), ("cookie", "b=2"), ("COOKIE", "c=3")]
    assert get(h, "Cookie") == "a=1; b=2; c=3"
    assert get(h, "host") == "h"


def test_content_length_ok():
    assert content_length([]) is None
    assert content_length([("Content-Length", "0")]) == 0
    assert content_length([("content-length", " 128 ")]) == 128
    assert content_length([("Content-Length", "5"), ("CONTENT-LENGTH", "5")]) == 5
    assert content_length([("Content-Length", "7, 7, 7")]) == 7
    assert content_length([("Content-Length", "007")]) == 7


@pytest.mark.parametrize("values", [
    ["5", "6"], ["5, 6"], ["-1"], ["+5"], [""], ["abc"], ["5,"], ["1.5"], ["0x10"], ["\u0663"], ["12 3"],
])
def test_content_length_errors(values):
    with pytest.raises(ValueError):
        content_length([("Content-Length", v) for v in values])


def test_accept_encodings_order_and_q():
    h = [("Accept-Encoding", "gzip;q=0.8, br, deflate;q=0.5, identity;q=0, *;q=0.1")]
    assert accept_encodings(h) == ["br", "gzip", "deflate", "*"]
    assert accept_encodings([("accept-encoding", "GZIP , BR")]) == ["gzip", "br"]
    assert accept_encodings([("Accept-Encoding", "a;q=0.5, b;q=0.5, c;q=1")]) == ["c", "a", "b"]
    assert accept_encodings([("Accept-Encoding", "gzip; level=5; q=0.3, br;q=0.3, ,")]) == ["gzip", "br"]
    assert accept_encodings([("Accept-Encoding", "gzip;q=0")]) == []
    assert accept_encodings([("Accept-Encoding", "")]) == []
    assert accept_encodings([("Host", "x")]) == []
    assert accept_encodings([("Accept-Encoding", "gzip"), ("Accept-Encoding", "br;q=0.9")]) == ["gzip", "br"]


@pytest.mark.parametrize("bad", ["gzip;q=abc", "gzip;q=1.5", "gzip;q=-0.1", "gzip;q=", "gzip;q=nan"])
def test_accept_encodings_bad_q(bad):
    with pytest.raises(ValueError):
        accept_encodings([("Accept-Encoding", bad)])


def test_keep_alive():
    assert keep_alive((1, 1), []) is True
    assert keep_alive((1, 1), [("Connection", "close")]) is False
    assert keep_alive((1, 1), [("Connection", "Keep-Alive, Close")]) is False
    assert keep_alive((1, 1), [("connection", "upgrade, keep-alive")]) is True
    assert keep_alive((1, 0), []) is False
    assert keep_alive((1, 0), [("Connection", "keep-alive")]) is True
    assert keep_alive((1, 0), [("Connection", "Keep-Alive")]) is True
    assert keep_alive((1, 0), [("Connection", "keep-alive, close")]) is False
    assert keep_alive((1, 0), [("Connection", "upgrade")]) is False
    assert keep_alive((2, 0), [("Connection", "close")]) is False
    assert keep_alive((1, 1), [("Connection", "closed")]) is True
    assert keep_alive((1, 1), [("Connection", "keep-alive"), ("Connection", "close")]) is False
