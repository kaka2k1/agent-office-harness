import pytest

from ipv6 import classify, compress, expand, is_equal


def test_expand_basic():
    assert expand("::1") == "0000:0000:0000:0000:0000:0000:0000:0001"
    assert expand("::") == "0000:0000:0000:0000:0000:0000:0000:0000"
    assert expand("2001:DB8::ff00:42:8329") == "2001:0db8:0000:0000:0000:ff00:0042:8329"
    assert expand("1:2:3:4:5:6:7:8") == "0001:0002:0003:0004:0005:0006:0007:0008"


def test_expand_edges_of_double_colon():
    assert expand("1::") == "0001:0000:0000:0000:0000:0000:0000:0000"
    assert expand("1:2:3:4:5:6:7::") == "0001:0002:0003:0004:0005:0006:0007:0000"
    assert expand("::2:3:4:5:6:7:8") == "0000:0002:0003:0004:0005:0006:0007:0008"


def test_expand_embedded_ipv4():
    assert expand("::ffff:192.168.1.1") == "0000:0000:0000:0000:0000:ffff:c0a8:0101"
    assert expand("64:ff9b::10.0.0.255") == "0064:ff9b:0000:0000:0000:0000:0a00:00ff"
    assert expand("1:2:3:4:5:6:1.2.3.4") == "0001:0002:0003:0004:0005:0006:0102:0304"


def test_compress_longest_run():
    assert compress("2001:0db8:0000:0000:0001:0000:0000:0001") == "2001:db8::1:0:0:1"
    assert compress("2001:db8:0:0:0:1:0:0") == "2001:db8::1:0:0"
    assert compress("0:0:1:0:0:0:0:1") == "0:0:1::1"


def test_compress_single_zero_group_not_compressed():
    assert compress("2001:db8:0:1:1:1:1:1") == "2001:db8:0:1:1:1:1:1"
    assert compress("1:0:3:4:5:6:7:8") == "1:0:3:4:5:6:7:8"
    assert compress("1:2:3:4:5:6:7:0") == "1:2:3:4:5:6:7:0"
    assert compress("0:2:3:4:5:6:7:8") == "0:2:3:4:5:6:7:8"


def test_compress_tie_first_run_wins():
    assert compress("2001:0:0:1:0:0:5:1") == "2001::1:0:0:5:1"
    assert compress("1:0:0:2:0:0:3:4") == "1::2:0:0:3:4"
    assert compress("0:0:1:2:3:4:0:0") == "::1:2:3:4:0:0"


def test_compress_special_values():
    assert compress("0:0:0:0:0:0:0:0") == "::"
    assert compress("0000:0000:0000:0000:0000:0000:0000:0001") == "::1"
    assert compress("FE80:0:0:0:ABCD:0:0:1") == "fe80::abcd:0:0:1"
    assert compress("1:2:3:4:5:6:7:8") == "1:2:3:4:5:6:7:8"
    assert compress("ABCD:EF01:2345:6789:ABCD:EF01:2345:6789") == "abcd:ef01:2345:6789:abcd:ef01:2345:6789"


def test_compress_embedded_ipv4_and_already_short():
    assert compress("::ffff:192.168.1.1") == "::ffff:c0a8:101"
    assert compress("2001:db8::1") == "2001:db8::1"
    assert compress("2001:db8:0:0:1::") == "2001:db8:0:0:1::"


@pytest.mark.parametrize("bad", [
    "", ":::", "1::2::3", "1:2:3:4:5:6:7", "1:2:3:4:5:6:7:8:9", "1:2:3:4:5:6:7:8::",
    "12345::1", "g::1", "1:2:3:4:5:6:7::8:9", ":1:2:3:4:5:6:7", "1:2:3:4:5:6:7:",
    "1.2.3.4::", "::1.2.3.4:5", "::256.1.1.1", "::1.2.3", "1::2:", ":1::2",
])
def test_invalid_addresses_raise(bad):
    with pytest.raises(ValueError):
        expand(bad)
    with pytest.raises(ValueError):
        compress(bad)


def test_non_string_invalid():
    with pytest.raises(ValueError):
        expand(None)
    with pytest.raises(ValueError):
        compress(12345)


def test_is_equal():
    assert is_equal("2001:db8::1", "2001:0DB8:0:0:0:0:0:1")
    assert is_equal("::ffff:1.2.3.4", "0:0:0:0:0:ffff:102:304")
    assert not is_equal("2001:db8::1", "2001:db8::2")
    with pytest.raises(ValueError):
        is_equal("2001:db8::1", "nope")


def test_classify():
    assert classify("::") == "unspecified"
    assert classify("0:0:0:0:0:0:0:0") == "unspecified"
    assert classify("::1") == "loopback"
    assert classify("fe80::1") == "link-local"
    assert classify("FEBF:ffff::1") == "link-local"
    assert classify("fec0::1") == "other"
    assert classify("fe7f::1") == "other"
    assert classify("fc00::1") == "unique-local"
    assert classify("fdff::1") == "unique-local"
    assert classify("fe00::1") == "other"
    assert classify("ff02::1") == "multicast"
    assert classify("2001:db8::1") == "other"
    with pytest.raises(ValueError):
        classify("fe80")
