import pytest

from accesslog import (bytes_by_class, code_histogram, error_rate, parse_line, status_histogram,
                       top_error_paths)


def L(path="/", status=200, size=100, method="GET", ip="10.0.0.1", proto=" HTTP/1.1"):
    return '%s - - [10/Oct/2023:13:55:36 +0000] "%s %s%s" %s %s' % (ip, method, path, proto, status, size)


LOGS = [
    L("/", 200, 500),
    L("/index.html", 200, 1500),
    L("/old", 301, "-"),
    L("/missing?id=1", 404, 120),
    L("/missing?id=2", 404, 120),
    L("/missing", 404, "-"),
    L("/api/save", 500, 0, "POST"),
    L("/api/save?retry=1", 503, 30, "POST"),
    L("/health", 204, 0),
    "",
    "   ",
    "garbage line",
    '10.0.0.9 - - [10/Oct/2023:13:55:36 +0000] "-" 408 0',
    L("/x", 999, 1),
]


def test_parse_line_basic():
    rec = parse_line('10.0.0.1 - - [10/Oct/2023:13:55:36 +0000] "GET /a/b?x=1 HTTP/1.1" 200 2326')
    assert rec == {"ip": "10.0.0.1", "method": "GET", "path": "/a/b", "status": 200, "size": 2326}


def test_parse_line_dash_size_is_zero():
    rec = parse_line(L("/old", 304, "-"))
    assert rec is not None and rec["size"] == 0 and rec["status"] == 304


def test_parse_line_path_variants():
    assert parse_line(L("/a/", 200))["path"] == "/a/"
    assert parse_line(L("/a/?q=1&r=2", 200))["path"] == "/a/"
    assert parse_line(L("/a", 200, proto=""))["path"] == "/a"
    assert parse_line("  " + L("/pad") + "  \n")["path"] == "/pad"
    assert parse_line(L("/p", 200, method="DELETE"))["method"] == "DELETE"


@pytest.mark.parametrize("line", [
    "", "garbage", L("/x", 99), L("/x", 600), L("/x", 20), L("/x", "abc"),
    '10.0.0.9 - - [10/Oct/2023:13:55:36 +0000] "-" 408 0',
    '10.0.0.1 - - [10/Oct/2023:13:55:36 +0000] "GET /x HTTP/1.1" 200',
])
def test_parse_line_malformed(line):
    assert parse_line(line) is None


def test_status_histogram():
    assert status_histogram(LOGS) == {
        "1xx": 0, "2xx": 3, "3xx": 1, "4xx": 3, "5xx": 2, "malformed": 3,
    }


def test_status_histogram_empty_and_blank_only():
    zero = {"1xx": 0, "2xx": 0, "3xx": 0, "4xx": 0, "5xx": 0, "malformed": 0}
    assert status_histogram([]) == zero
    assert status_histogram(["", "  ", "\n"]) == zero


def test_status_histogram_accepts_iterator_and_1xx():
    h = status_histogram(iter([L("/", 101), L("/", 100)]))
    assert h["1xx"] == 2 and h["malformed"] == 0


def test_code_histogram_sorted_by_code():
    h = code_histogram(LOGS)
    assert h == {200: 2, 204: 1, 301: 1, 404: 3, 500: 1, 503: 1}
    assert list(h) == [200, 204, 301, 404, 500, 503]
    assert code_histogram([]) == {}


def test_error_rate_ignores_redirects_and_malformed():
    # 9 valid lines, errors = 3 (404) + 2 (5xx) = 5
    assert error_rate(LOGS) == round(5 / 9, 4)
    assert error_rate(LOGS) == 0.5556
    assert error_rate([L("/", 301), L("/", 302), L("/", 200)]) == 0.0
    assert error_rate(["junk", ""]) == 0.0
    assert error_rate([L("/", 404), L("/", 200), L("/", 200)]) == 0.3333


def test_top_error_paths_merges_query_variants():
    assert top_error_paths(LOGS) == [("/missing", 3), ("/api/save", 2)]
    assert top_error_paths(LOGS, n=1) == [("/missing", 3)]
    assert top_error_paths(LOGS, n=0) == []
    assert top_error_paths(LOGS, n=-2) == []


def test_top_error_paths_tie_break_and_limit():
    logs = [L("/b", 404), L("/a", 500), L("/c", 404), L("/c", 404), L("/d", 403), L("/a", 502)]
    assert top_error_paths(logs, n=3) == [("/a", 2), ("/c", 2), ("/b", 1)]
    assert top_error_paths(logs, n=10) == [("/a", 2), ("/c", 2), ("/b", 1), ("/d", 1)]
    assert top_error_paths([L("/ok", 200), L("/redir", 301)]) == []


def test_bytes_by_class():
    assert bytes_by_class(LOGS) == {"1xx": 0, "2xx": 2000, "3xx": 0, "4xx": 240, "5xx": 30}
    assert bytes_by_class([]) == {"1xx": 0, "2xx": 0, "3xx": 0, "4xx": 0, "5xx": 0}
