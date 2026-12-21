import pytest

from slip import encode, Decoder


def test_encode_plain():
    assert encode(b"\x01\x02") == b"\xc0\x01\x02\xc0"
    assert encode(b"") == b"\xc0\xc0"


def test_encode_special_bytes():
    assert encode(b"\x01\xc0\x02") == b"\xc0\x01\xdb\xdc\x02\xc0"
    assert encode(b"\xdb") == b"\xc0\xdb\xdd\xc0"
    assert encode(b"\xc0\xdb") == b"\xc0\xdb\xdc\xdb\xdd\xc0"
    assert encode(b"\xdb\xdc") == b"\xc0\xdb\xdd\xdc\xc0"


def test_decode_back_to_back_frames():
    d = Decoder()
    assert d.feed(encode(b"abc") + encode(b"\xc0\xdb\x00")) == [b"abc", b"\xc0\xdb\x00"]
    assert d.errors == 0


def test_empty_frames_are_ignored():
    d = Decoder()
    assert d.feed(b"\xc0\xc0\xc0\x01\xc0\xc0") == [b"\x01"]
    assert d.feed(encode(b"")) == []
    assert d.errors == 0


def test_frame_without_leading_end():
    d = Decoder()
    assert d.feed(b"\x01\x02\xc0") == [b"\x01\x02"]


def test_partial_frame_kept_between_feeds():
    d = Decoder()
    assert d.feed(b"\xc0\x01\x02") == []
    assert d.feed(b"\x03\xc0") == [b"\x01\x02\x03"]


def test_escape_split_across_chunks():
    payload = b"\x01\xc0\xdb\x02"
    stream = encode(payload)
    d = Decoder()
    got = []
    for i in range(len(stream)):
        got += d.feed(stream[i:i + 1])
    assert got == [payload]
    assert d.errors == 0
    d2 = Decoder()
    assert d2.feed(b"\xc0\x07\xdb") == []
    assert d2.feed(b"\xdc\x08\xc0") == [b"\x07\xc0\x08"]


def test_invalid_escape_drops_frame_and_resyncs():
    d = Decoder()
    out = d.feed(b"\xc0\x01\xdb\x41\x02\xc0\x03\xc0")
    assert out == [b"\x03"]
    assert d.errors == 1


def test_esc_followed_by_end():
    d = Decoder()
    out = d.feed(b"\xc0\x01\xdb\xc0\x05\xc0")
    assert out == [b"\x05"]
    assert d.errors == 1


def test_errors_accumulate_and_decoder_recovers():
    d = Decoder()
    d.feed(b"\xc0\xdb\x00\xc0")
    d.feed(b"\xc0\xdb\x01\x09\x09\xc0")
    assert d.errors == 2
    assert d.feed(encode(b"ok")) == [b"ok"]
    assert d.errors == 2


def test_max_len():
    d = Decoder(max_len=3)
    assert d.feed(encode(b"abc")) == [b"abc"]
    assert d.errors == 0
    assert d.feed(encode(b"abcd")) == []
    assert d.errors == 1
    assert d.feed(encode(b"xy")) == [b"xy"]
    assert d.errors == 1


def test_max_len_counts_unescaped_bytes():
    d = Decoder(max_len=2)
    assert d.feed(encode(b"\xc0\xdb")) == [b"\xc0\xdb"]
    assert d.feed(encode(b"\xc0\xdb\xc0")) == []
    assert d.errors == 1


def test_roundtrip_all_byte_values():
    payload = bytes(range(256))
    d = Decoder()
    assert d.feed(encode(payload)) == [payload]
