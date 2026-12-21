import copy

import pytest

from srt import parse_time, format_time, parse, shift, render

SAMPLE = "1\n00:00:01,000 --> 00:00:02,500\nHello\n\n2\n00:00:03,000 --> 00:00:04,000\nline one\nline two\n"


def test_parse_time():
    assert parse_time("01:02:03,004") == 3723004
    assert parse_time("00:00:00,000") == 0
    assert parse_time("100:00:00,000") == 360000000
    assert parse_time(" 00:00:01.250 ") == 1250


@pytest.mark.parametrize("bad", ["1:00:00,000", "00:00:00,5", "00:60:00,000", "00:00:61,000", "abc", "", "00:00:00:000"])
def test_parse_time_rejects(bad):
    with pytest.raises(ValueError):
        parse_time(bad)


def test_format_time():
    assert format_time(3723004) == "01:02:03,004"
    assert format_time(5) == "00:00:00,005"
    assert format_time(0) == "00:00:00,000"
    assert format_time(360000000) == "100:00:00,000"
    assert format_time(59999) == "00:00:59,999"
    with pytest.raises(ValueError):
        format_time(-1)


def test_parse_basic():
    cues = parse(SAMPLE)
    assert cues == [
        {"index": 1, "start": 1000, "end": 2500, "text": "Hello"},
        {"index": 2, "start": 3000, "end": 4000, "text": "line one\nline two"},
    ]


def test_parse_crlf_bom_and_no_trailing_newline():
    text = "﻿" + SAMPLE.replace("\n", "\r\n").rstrip("\r\n")
    assert parse(text) == parse(SAMPLE)


def test_parse_extra_blank_and_whitespace_lines():
    text = "\n\n1\n00:00:01,000 --> 00:00:02,000\nA\n\n\n   \n7\n00:00:03,000 --> 00:00:04,000\nB\n\n\n"
    cues = parse(text)
    assert [c["index"] for c in cues] == [1, 7]
    assert [c["text"] for c in cues] == ["A", "B"]


def test_parse_empty_text_cue_and_empty_file():
    assert parse("") == []
    assert parse(" \n\n") == []
    cues = parse("1\n00:00:01,000 --> 00:00:02,000\n")
    assert cues == [{"index": 1, "start": 1000, "end": 2000, "text": ""}]


@pytest.mark.parametrize("bad", [
    "1\n00:00:01,000 --> 00:00:00,500\nx\n",
    "1\n00:00:01,000 -> 00:00:02,000\nx\n",
    "1\n",
    "x\n00:00:01,000 --> 00:00:02,000\nx\n",
    "1\n00:00:01,000 --> 00:00:61,000\nx\n",
])
def test_parse_rejects(bad):
    with pytest.raises(ValueError):
        parse(bad)


CUES = [{"index": 1, "start": 1000, "end": 2000, "text": "a"}, {"index": 2, "start": 3000, "end": 4000, "text": "b"}]


def test_shift_forward_and_input_untouched():
    snapshot = copy.deepcopy(CUES)
    out = shift(CUES, 500)
    assert [(c["start"], c["end"]) for c in out] == [(1500, 2500), (3500, 4500)]
    assert CUES == snapshot
    out[0]["text"] = "changed"
    assert CUES == snapshot


def test_shift_backward_clamps_start_at_zero():
    snapshot = copy.deepcopy(CUES)
    out = shift(CUES, -1500)
    assert [(c["start"], c["end"], c["text"]) for c in out] == [(0, 500, "a"), (1500, 2500, "b")]
    assert CUES == snapshot


def test_shift_drops_cues_ending_at_or_before_zero():
    out = shift(CUES, -2000)
    assert [(c["start"], c["end"], c["text"]) for c in out] == [(1000, 2000, "b")]
    assert shift(CUES, -4000) == []
    assert shift([], 100) == []


def test_render_roundtrip_and_renumbering():
    assert render(parse(SAMPLE)) == SAMPLE
    assert render(shift(CUES, -2000)) == "1\n00:00:01,000 --> 00:00:02,000\nb\n"
    assert render([]) == ""
    assert render([{"index": 9, "start": 0, "end": 1000, "text": ""}]) == "1\n00:00:00,000 --> 00:00:01,000\n"
