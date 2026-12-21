import base64

import pytest

from base32codec import b32decode, b32encode


def test_rfc_vectors_padded():
    vectors = {
        b"": "",
        b"f": "MY======",
        b"fo": "MZXQ====",
        b"foo": "MZXW6===",
        b"foob": "MZXW6YQ=",
        b"fooba": "MZXW6YTB",
        b"foobar": "MZXW6YTBOI======",
    }
    for raw, enc in vectors.items():
        assert b32encode(raw) == enc
        assert b32decode(enc) == raw


def test_rfc_vectors_hex_alphabet():
    vectors = {
        b"f": "CO======",
        b"fo": "CPNG====",
        b"foo": "CPNMU===",
        b"foob": "CPNMUOG=",
        b"fooba": "CPNMUOJ1",
        b"foobar": "CPNMUOJ1E8======",
    }
    for raw, enc in vectors.items():
        assert b32encode(raw, alphabet="hex") == enc
        assert b32decode(enc, alphabet="hex") == raw


def test_no_padding_for_multiples_of_five_bytes():
    assert b32encode(b"12345") == "GEZDGNBV"
    assert b32encode(b"1234567890") == "GEZDGNBVGY3TQOJQ"
    assert not b32encode(bytes(range(15))).endswith("=")


def test_pad_false():
    assert b32encode(b"f", pad=False) == "MY"
    assert b32encode(b"foob", pad=False) == "MZXW6YQ"
    assert b32encode(b"fooba", pad=False) == "MZXW6YTB"
    assert b32encode(b"", pad=False) == ""


def test_roundtrip_all_lengths_matches_stdlib():
    data = bytes((i * 37 + 11) % 256 for i in range(40))
    for n in range(len(data) + 1):
        chunk = data[:n]
        assert b32encode(chunk) == base64.b32encode(chunk).decode()
        assert b32decode(b32encode(chunk)) == chunk
        assert b32decode(b32encode(chunk, pad=False)) == chunk
        assert b32decode(b32encode(chunk, alphabet="hex", pad=False), alphabet="hex") == chunk


def test_decode_case_insensitive_and_separators():
    assert b32decode("mzxw6ytboi======") == b"foobar"
    assert b32decode("MzXw 6YTB-OI") == b"foobar"
    assert b32decode("MZXW\n6YTB\r\n\tOI======") == b"foobar"
    assert b32decode("  ") == b""
    assert b32decode("") == b""
    assert b32decode("c-pnm uoj1", alphabet="hex") == b"fooba"


def test_bytearray_accepted():
    assert b32encode(bytearray(b"foo")) == "MZXW6==="


@pytest.mark.parametrize("bad", ["MY==", "MY=======", "MY=====", "MZXW6Y=", "MZXW6YTB=",
                                 "M=Y=====", "=MY=====", "MY======MY======"])
def test_wrong_padding_rejected(bad):
    with pytest.raises(ValueError):
        b32decode(bad)


@pytest.mark.parametrize("bad", ["M", "MZX", "MZXW6Y", "MZXW6YTBO", "MZXW6YTBOIA", "M======="])
def test_bad_length_rejected(bad):
    with pytest.raises(ValueError):
        b32decode(bad)


@pytest.mark.parametrize("bad", ["MZ======", "MZXR====", "MZXW6YR=", "MZXW6YTBOZ======", "MZXW6Y1="])
def test_nonzero_trailing_bits_and_bad_chars_rejected(bad):
    with pytest.raises(ValueError):
        b32decode(bad)


def test_alphabet_specific_characters():
    with pytest.raises(ValueError):
        b32decode("MZXW1YTB")  # '1' is not in the std alphabet
    with pytest.raises(ValueError):
        b32decode("CPNMUOJ8", alphabet="std")
    with pytest.raises(ValueError):
        b32decode("CPNMUOJW", alphabet="hex")  # 'W' is not in the hex alphabet
    with pytest.raises(ValueError):
        b32encode(b"x", alphabet="base32z")
    with pytest.raises(ValueError):
        b32decode("MY======", alphabet="nope")
    with pytest.raises(ValueError):
        b32decode(b"MY======")
