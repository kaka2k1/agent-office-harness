import pytest

from macaddr import (format_mac, int_to_mac, is_local, is_multicast, is_valid, mac_to_int, next_mac,
                     normalize, oui, parse)

REF = [0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF]


@pytest.mark.parametrize("s", [
    "aa:bb:cc:dd:ee:ff", "AA:BB:CC:DD:EE:FF", "Aa:bB:cC:dD:eE:fF",
    "AA-BB-CC-DD-EE-FF", "aa-bb-cc-dd-ee-ff",
    "aabb.ccdd.eeff", "AABB.CCDD.EEFF",
    "aabbccddeeff", "AABBCCDDEEFF",
    "  aa:bb:cc:dd:ee:ff \n",
])
def test_parse_accepted_forms(s):
    assert parse(s) == REF
    assert is_valid(s) is True


@pytest.mark.parametrize("s", [
    "a:b:c:d:e:f",
    "aa:bb:cc:dd:ee",
    "aa:bb:cc:dd:ee:ff:00",
    "aa:bb-cc:dd:ee:ff",
    "aa:bb:cc:dd:ee:gg",
    "0xaabbccddeeff",
    "aabbccddeef",
    "aabbccddeeff00",
    "aabb.ccdd",
    "aab.bccd.deeff",
    "+a:bb:cc:dd:ee:ff",
    "aa bb cc dd ee ff",
    "aa:b:cc:dd:ee:ff",
    "aaa:bb:cc:dd:ee:ff",
    "",
])
def test_parse_rejected(s):
    assert is_valid(s) is False
    with pytest.raises(ValueError):
        parse(s)


def test_is_valid_non_string():
    assert is_valid(None) is False
    assert is_valid(123456789012) is False


def test_format_styles():
    assert format_mac("AABBCCDDEEFF") == "aa:bb:cc:dd:ee:ff"
    assert format_mac("aa:bb:cc:dd:ee:ff", "dash") == "aa-bb-cc-dd-ee-ff"
    assert format_mac("aa:bb:cc:dd:ee:ff", "dot") == "aabb.ccdd.eeff"
    assert format_mac("aa:bb:cc:dd:ee:ff", "bare") == "aabbccddeeff"
    assert format_mac("aabb.ccdd.eeff", "dash", upper=True) == "AA-BB-CC-DD-EE-FF"
    assert format_mac("01:02:03:0a:0b:0c", "dot") == "0102.030a.0b0c"
    assert format_mac("01:02:03:0a:0b:0c", upper=True) == "01:02:03:0A:0B:0C"
    with pytest.raises(ValueError):
        format_mac("aa:bb:cc:dd:ee:ff", "weird")
    with pytest.raises(ValueError):
        format_mac("zz:bb:cc:dd:ee:ff")


def test_normalize():
    assert normalize("AA-BB-CC-DD-EE-FF") == "aa:bb:cc:dd:ee:ff"
    assert normalize(" 0001.0203.0405 ") == "00:01:02:03:04:05"


def test_multicast_bit():
    assert is_multicast("01:00:5e:00:00:01") is True
    assert is_multicast("ff:ff:ff:ff:ff:ff") is True
    assert is_multicast("00:11:22:33:44:55") is False
    assert is_multicast("02:00:00:00:00:00") is False
    assert is_multicast("03:00:00:00:00:00") is True
    assert is_multicast("00:00:00:00:00:01") is False   # only the FIRST octet matters


def test_local_bit_independent_of_multicast():
    assert is_local("02:00:00:00:00:00") is True
    assert is_local("01:00:5e:00:00:01") is False
    assert is_local("00:11:22:33:44:55") is False
    assert is_local("06:11:22:33:44:55") is True
    assert is_local("03:00:00:00:00:00") is True
    assert is_local("fe:ff:ff:ff:ff:ff") is True
    assert is_local("00:00:00:00:00:02") is False


def test_oui():
    assert oui("aa:bb:cc:dd:ee:ff") == "AA:BB:CC"
    assert oui("0001.0203.0405") == "00:01:02"


def test_int_conversions():
    assert mac_to_int("00:00:00:00:00:00") == 0
    assert mac_to_int("00:00:00:00:01:00") == 256
    assert mac_to_int("ff:ff:ff:ff:ff:ff") == 2 ** 48 - 1
    assert mac_to_int("01:00:00:00:00:00") == 2 ** 40
    assert int_to_mac(256) == "00:00:00:00:01:00"
    assert int_to_mac(2 ** 48 - 1) == "ff:ff:ff:ff:ff:ff"
    for bad in (-1, 2 ** 48):
        with pytest.raises(ValueError):
            int_to_mac(bad)


def test_next_mac_basic():
    assert next_mac("aa:bb:cc:dd:ee:fe") == "aa:bb:cc:dd:ee:ff"
    assert next_mac("aa:bb:cc:dd:ee:ff") == "aa:bb:cc:dd:ef:00"
    assert next_mac("AABB.CCDD.EE00", -1) == "aa:bb:cc:dd:ed:ff"
    assert next_mac("00:00:00:00:00:00", 0) == "00:00:00:00:00:00"
    assert next_mac("00:00:00:00:00:01", 10) == "00:00:00:00:00:0b"


def test_next_mac_wraps_around():
    assert next_mac("ff:ff:ff:ff:ff:ff") == "00:00:00:00:00:00"
    assert next_mac("00:00:00:00:00:00", -1) == "ff:ff:ff:ff:ff:ff"
    assert next_mac("ff:ff:ff:ff:ff:fe", 5) == "00:00:00:00:00:03"
    assert next_mac("00:00:00:00:00:02", -5) == "ff:ff:ff:ff:ff:fd"
