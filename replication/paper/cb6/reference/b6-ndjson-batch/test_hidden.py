import json

import pytest

from ndjson_batch import encode, line_size, make_batches, split_body, to_body


def test_encode_format():
    assert encode({"b": 1, "a": [1, 2], "c": "é"}) == '{"a":[1,2],"b":1,"c":"é"}'


def test_line_size_counts_bytes_not_chars():
    assert line_size({"a": 1}) == len('{"a":1}') + 1
    assert line_size({"a": "é"}) == 11
    assert line_size({"t": "Hà Nội"}) == len('{"t":"Hà Nội"}'.encode("utf-8")) + 1
    assert line_size({"t": "Hà Nội"}) > len('{"t":"Hà Nội"}') + 1


def test_empty_input():
    assert make_batches([], 100) == []


def test_greedy_split_and_order():
    recs = [{"i": i} for i in range(5)]          # each line is 8 bytes: {"i":0}\n
    assert line_size(recs[0]) == 8
    out = make_batches(recs, 20)
    assert out == [recs[0:2], recs[2:4], recs[4:5]]


def test_exact_fit_allowed():
    recs = [{"i": i} for i in range(4)]
    out = make_batches(recs, 16)                 # 2 lines fill exactly 16 bytes
    assert out == [recs[0:2], recs[2:4]]
    assert sum(line_size(r) for r in out[0]) == 16


def test_one_record_exactly_max():
    r = {"i": 1}
    assert make_batches([r], 8) == [[r]]
    with pytest.raises(ValueError):
        make_batches([r], 7)


def test_utf8_bytes_decide_the_split():
    a = {"t": "ààà"}      # 3 chars, 6 bytes
    b = {"t": "ààà"}
    size = line_size(a)
    assert size == len('{"t":"ààà"}'.encode("utf-8")) + 1
    assert make_batches([a, b], 2 * size) == [[a, b]]
    assert make_batches([a, b], 2 * size - 1) == [[a], [b]]
    # char-count based sizing would wrongly keep them together at this limit
    assert make_batches([a, b], 2 * size - 3) == [[a], [b]]


def test_max_records():
    recs = [{"i": i} for i in range(7)]
    out = make_batches(recs, 10_000, max_records=3)
    assert [len(b) for b in out] == [3, 3, 1]
    assert [r for b in out for r in b] == recs
    assert make_batches(recs, 10_000, max_records=1) == [[r] for r in recs]


def test_oversize_record_names_index():
    recs = [{"i": 1}, {"i": 2}, {"big": "x" * 50}]
    with pytest.raises(ValueError) as e:
        make_batches(recs, 20)
    assert "record 2" in str(e.value)


@pytest.mark.parametrize("mb,mr", [(0, None), (-5, None), (10, 0), (10, -1)])
def test_invalid_limits(mb, mr):
    with pytest.raises(ValueError):
        make_batches([{"a": 1}], mb, mr)


def test_body_roundtrip():
    batch = [{"k": "Đà Nẵng", "n": 1}, {"k": "x", "n": 2}]
    body = to_body(batch)
    assert isinstance(body, bytes)
    assert len(body) == sum(line_size(r) for r in batch)
    assert body.endswith(b"\n")
    assert split_body(body) == batch
    assert split_body(body + b"\n\n") == batch
    assert split_body(b"") == []
