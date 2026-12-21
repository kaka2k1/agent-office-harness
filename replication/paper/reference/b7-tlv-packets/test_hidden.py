import pytest

from tlv import decode, encode, find, get_all


def test_short_form_roundtrip():
    raw = encode([(0x01, b"\x10\x20"), (0x02, b"")])
    assert raw == b"\x01\x02\x10\x20\x02\x00"
    assert decode(raw) == [(1, b"\x10\x20"), (2, b"")]


@pytest.mark.parametrize("n,prefix", [
    (0, b"\x00"), (1, b"\x01"), (127, b"\x7f"),
    (128, b"\x81\x80"), (200, b"\x81\xc8"), (255, b"\x81\xff"),
    (256, b"\x82\x01\x00"), (1000, b"\x82\x03\xe8"), (65535, b"\x82\xff\xff"),
])
def test_length_boundaries(n, prefix):
    value = bytes([7]) * n
    raw = encode([(0x04, value)])
    assert raw == b"\x04" + prefix + value
    assert decode(raw) == [(0x04, value)]


def test_value_too_long():
    with pytest.raises(ValueError):
        encode([(0x04, b"x" * 65536)])
    # constructed body longer than 0xffff after encoding children
    kids = [(0x04, b"y" * 200)] * 400
    with pytest.raises(ValueError):
        encode([(0x30, kids)])


def test_constructed_nesting():
    tree = [(0x30, [(0x01, b"a"), (0x31, [(0x02, b"bc"), (0x02, b"")]), (0x01, b"d")]), (0x05, b"z")]
    raw = encode(tree)
    assert decode(raw) == tree
    assert decode(encode([(0x30, [])])) == [(0x30, [])]


def test_exact_bytes_of_nested_packet():
    tree = [(0x30, [(0x01, b"a"), (0x31, [(0x02, b"bc")])])]
    assert encode(tree) == b"\x30\x09\x01\x01a\x31\x04\x02\x02bc"
    assert decode(b"\x30\x09\x01\x01a\x31\x04\x02\x02bc") == tree


def test_padding_bytes_are_skipped():
    assert decode(b"\x00\x00\x01\x01a\x00\x02\x01b\x00") == [(1, b"a"), (2, b"b")]
    assert decode(b"\x00") == []
    assert decode(b"\x00\x00\x00") == []
    # padding inside a constructed value, and zero bytes as data
    assert decode(b"\x30\x06\x00\x01\x01\x00\x00\x00") == [(0x30, [(1, b"\x00")])]
    assert decode(b"\x30\x07\x00\x01\x01a\x00\x00\x00") == [(0x30, [(1, b"a")])]
    assert decode(b"\x01\x03\x00\x00\x00") == [(1, b"\x00\x00\x00")]


@pytest.mark.parametrize("bad", [
    b"\x01", b"\x01\x02a", b"\x01\x81", b"\x01\x82\x01", b"\x01\x81\x05" + b"x" * 5,
    b"\x01\x82\x00\x80" + b"x" * 128, b"\x01\x80", b"\x01\x83\x00\x00\x01x",
    b"\x01\x01a\x02", b"\x30\x03\x01\x05a", b"\x30\x02\x01",
])
def test_decode_errors(bad):
    with pytest.raises(ValueError):
        decode(bad)


def test_non_minimal_boundary_accepted_forms():
    assert decode(b"\x01\x81\x80" + b"x" * 128) == [(1, b"x" * 128)]
    assert decode(b"\x01\x82\x01\x00" + b"x" * 256) == [(1, b"x" * 256)]
    assert decode(b"\x01\x7f" + b"x" * 127) == [(1, b"x" * 127)]


def test_encode_validation():
    for bad in ([(0, b"")], [(256, b"")], [(-1, b"")], [("a", b"")], [(1.0, b"")],
                [(0x01, "text")], [(0x01, [(0x02, b"")])], [(0x30, b"raw")], [(0x30, [(0x02, "x")])],
                [(0x30, [(0, b"")])], [5], [(1,)]):
        with pytest.raises(ValueError):
            encode(bad)
    assert encode([(0x01, bytearray(b"ab"))]) == b"\x01\x02ab"
    assert encode(((0x30, ((0x01, b"a"),)),)) == b"\x30\x03\x01\x01a"
    assert encode([]) == b""
    assert decode(b"") == []


def test_find_paths():
    tree = decode(encode([
        (0x30, [(0x01, b"a"), (0x31, [(0x02, b"first"), (0x02, b"second")]), (0x31, [(0x03, b"other")])]),
        (0x05, b"x"),
        (0x30, [(0x02, b"late")]),
    ]))
    assert find(tree, [0x05]) == b"x"
    assert find(tree, [0x30, 0x01]) == b"a"
    assert find(tree, [0x30, 0x31, 0x02]) == b"first"
    assert find(tree, [0x30]) == [(0x01, b"a"), (0x31, [(0x02, b"first"), (0x02, b"second")]), (0x31, [(0x03, b"other")])]
    assert find(tree, [0x30, 0x31]) == [(0x02, b"first"), (0x02, b"second")]


def test_find_no_backtracking_and_missing():
    tree = [(0x30, [(0x01, b"a")]), (0x30, [(0x02, b"late")])]
    assert find(tree, [0x30, 0x02]) is None   # only the first 0x30 is explored
    assert find(tree, [0x99]) is None
    assert find(tree, []) is None
    assert find([(0x01, b"p")], [0x01, 0x02]) is None   # primitive cannot be descended into
    assert find([], [0x01]) is None
    assert find([(0x30, [])], [0x30]) == []


def test_get_all():
    nodes = [(0x01, b"a"), (0x02, b"b"), (0x01, b"c"), (0x30, [(0x01, b"nested")])]
    assert get_all(nodes, 0x01) == [b"a", b"c"]
    assert get_all(nodes, 0x30) == [[(0x01, b"nested")]]
    assert get_all(nodes, 0x07) == []
