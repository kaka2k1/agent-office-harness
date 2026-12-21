import pytest

from loglevels import effective_level, filter_records, filter_text, level_value, parse_records, parse_rules

LOG = "\n".join([
    "2026-03-01T10:00:00 INFO core: boot ok",
    "2026-03-01T10:00:01 DEBUG net.http: GET /status",
    "2026-03-01T10:00:02 WARN net.http: timeout: retry 3",
    "2026-03-01T10:00:03 ERROR core: crash",
    "Traceback (most recent call last):",
    '  File "x.py", line 1, in <module>',
    "ValueError: boom",
    "2026-03-01T10:00:04 TRACE network: raw frame",
    "2026-03-01T10:00:05 error net: link down",
    "2026-03-01T10:00:06 INFO net.mqtt.client: connected",
])


def test_level_value_and_aliases():
    assert [level_value(n) for n in ("TRACE", "debug", "Info", "WARN", "error", "FATAL")] == [0, 1, 2, 3, 4, 5]
    assert level_value("warning") == 3
    assert level_value("ERR") == 4
    assert level_value("crit") == 5
    assert level_value("CRITICAL") == 5
    for bad in ("", "notice", "WARNINGS", "ERRORS"):
        with pytest.raises(ValueError):
            level_value(bad)


def test_parse_records_basic():
    recs = parse_records(LOG)
    assert [r["level"] for r in recs] == ["INFO", "DEBUG", "WARN", "ERROR", "TRACE", "ERROR", "INFO"]
    assert recs[2] == {"ts": "2026-03-01T10:00:02", "level": "WARN", "component": "net.http",
                       "message": "timeout: retry 3", "raw": "2026-03-01T10:00:02 WARN net.http: timeout: retry 3"}
    assert recs[3]["message"] == "crash"
    assert recs[3]["raw"] == "\n".join([
        "2026-03-01T10:00:03 ERROR core: crash", "Traceback (most recent call last):",
        '  File "x.py", line 1, in <module>', "ValueError: boom"])
    assert recs[5]["level"] == "ERROR"          # canonical upper-case name


def test_parse_records_alias_levels_and_empty_message():
    recs = parse_records("t1 warning a.b: x\nt2 CRIT c:\nt3 err d: ")
    assert [(r["level"], r["component"], r["message"]) for r in recs] == [
        ("WARN", "a.b", "x"), ("FATAL", "c", ""), ("ERROR", "d", "")]
    assert recs[0]["raw"] == "t1 warning a.b: x"


def test_unknown_level_line_is_continuation_not_header():
    text = "t1 INFO app: start\n10:00:01 MESSAGE x: looks like a header\nt3 INFO app: next"
    recs = parse_records(text)
    assert len(recs) == 2
    assert recs[0]["raw"] == "t1 INFO app: start\n10:00:01 MESSAGE x: looks like a header"
    assert recs[0]["message"] == "start"
    assert recs[1]["raw"] == "t3 INFO app: next"


def test_blank_lines_leading_continuations_and_crlf():
    text = "orphan line\n\n  \nt1 INFO a: one\r\n\r\n  indented\r\nt2 WARN a: two\r\n"
    recs = parse_records(text)
    assert len(recs) == 2
    assert recs[0]["raw"] == "t1 INFO a: one\n  indented"
    assert recs[0]["message"] == "one"
    assert recs[1]["raw"] == "t2 WARN a: two"
    assert parse_records("") == []
    assert parse_records("only\nplain\ntext") == []


def test_parse_rules():
    assert parse_rules("") == (2, {})
    assert parse_rules("  ") == (2, {})
    assert parse_rules("WARN") == (3, {})
    assert parse_rules("net=DEBUG") == (2, {"net": 1})
    assert parse_rules(" warning , net = debug,,net.http=ERROR , ") == (3, {"net": 1, "net.http": 4})
    assert parse_rules("net=DEBUG,net=fatal") == (2, {"net": 5})
    assert parse_rules("a=TRACE,ERR") == (4, {"a": 0})


@pytest.mark.parametrize("bad", ["WARN,ERROR", "net=LOUD", "=INFO", "LOUD", "a=INFO,b=", "INFO,,DEBUG"])
def test_parse_rules_errors(bad):
    with pytest.raises(ValueError):
        parse_rules(bad)


def test_effective_level_dot_boundary():
    ov = {"net": 1}
    assert effective_level("net", 3, ov) == 1
    assert effective_level("net.http", 3, ov) == 1
    assert effective_level("net.http.client", 3, ov) == 1
    assert effective_level("network", 3, ov) == 3
    assert effective_level("netx.y", 3, ov) == 3
    assert effective_level("ne", 3, ov) == 3
    assert effective_level("core", 3, {}) == 3


def test_effective_level_longest_key_wins():
    ov = {"net": 1, "net.http": 4, "net.http.tls": 0}
    assert effective_level("net.mqtt", 2, ov) == 1
    assert effective_level("net.http", 2, ov) == 4
    assert effective_level("net.http.client", 2, ov) == 4
    assert effective_level("net.http.tls.hs", 2, ov) == 0
    ov2 = {"net.http": 4, "net": 1}       # dictionary order must not matter
    assert effective_level("net.http.x", 2, ov2) == 4


def test_filter_records_default_threshold_keeps_equal():
    recs = filter_records(LOG, "INFO")
    assert [r["ts"][-2:] for r in recs] == ["00", "02", "03", "05", "06"]
    recs = filter_records(LOG, "WARN")
    assert [r["level"] for r in recs] == ["WARN", "ERROR", "ERROR"]
    assert [r["level"] for r in filter_records(LOG, "TRACE")] == ["INFO", "DEBUG", "WARN", "ERROR", "TRACE", "ERROR", "INFO"]
    assert [r["level"] for r in filter_records(LOG, "FATAL")] == []


def test_filter_records_component_overrides():
    # net.* is chatty (DEBUG), net.mqtt.* is quiet, "network" is not covered by "net"
    spec = "ERROR,net=DEBUG,net.mqtt=FATAL"
    recs = filter_records(LOG, spec)
    assert [(r["component"], r["level"]) for r in recs] == [
        ("net.http", "DEBUG"), ("net.http", "WARN"), ("core", "ERROR"), ("net", "ERROR")]
    spec2 = "net=TRACE,network=ERROR"
    recs2 = filter_records(LOG, spec2)
    assert [r["component"] for r in recs2] == ["core", "net.http", "net.http", "core", "net", "net.mqtt.client"]


def test_filter_text_continuations_follow_their_record():
    out = filter_text(LOG, "ERROR")
    assert out == "\n".join([
        "2026-03-01T10:00:03 ERROR core: crash", "Traceback (most recent call last):",
        '  File "x.py", line 1, in <module>', "ValueError: boom",
        "2026-03-01T10:00:05 error net: link down"])
    # the traceback belongs to the ERROR record: dropped together with it at FATAL
    assert filter_text(LOG, "FATAL") == ""
    # a dropped record takes its continuation lines with it
    text = "t1 DEBUG a: dbg\n  detail of dbg\nt2 INFO a: info\n  detail of info"
    assert filter_text(text, "INFO") == "t2 INFO a: info\n  detail of info"
    assert filter_text(text, "DEBUG") == text
    assert filter_text(text, "a=ERROR") == ""
    assert filter_text("", "INFO") == ""


def test_filter_invalid_spec_raises():
    with pytest.raises(ValueError):
        filter_records(LOG, "net=LOUD")
    with pytest.raises(ValueError):
        filter_text(LOG, "INFO,WARN")
