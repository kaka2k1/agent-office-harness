import pytest

from cidr import (allocate, contains, int_to_ip, ip_to_int, overlaps, parse_cidr,
                  prefix_for_hosts, unused_addresses, usable_range)


def test_ip_roundtrip():
    assert ip_to_int("0.0.0.0") == 0
    assert ip_to_int("10.0.0.1") == 167772161
    assert ip_to_int("255.255.255.255") == 2 ** 32 - 1
    assert int_to_ip(167772161) == "10.0.0.1"
    assert int_to_ip(0) == "0.0.0.0"
    assert int_to_ip(2 ** 32 - 1) == "255.255.255.255"
    assert int_to_ip(ip_to_int("192.168.17.200")) == "192.168.17.200"


@pytest.mark.parametrize("bad", ["1.2.3", "1.2.3.4.5", "256.1.1.1", "1.2.3.-4", "01.2.3.4", "1.2.3.04",
                                  "a.b.c.d", "1..2.3", "", "1.2.3.4 ", "١.2.3.4"])
def test_ip_to_int_rejects(bad):
    with pytest.raises(ValueError):
        ip_to_int(bad)


def test_int_to_ip_range():
    with pytest.raises(ValueError):
        int_to_ip(-1)
    with pytest.raises(ValueError):
        int_to_ip(2 ** 32)


def test_parse_cidr():
    assert parse_cidr("10.0.0.0/24") == (167772160, 24)
    assert parse_cidr("0.0.0.0/0") == (0, 0)
    assert parse_cidr("10.0.0.7/32") == (167772167, 32)
    assert parse_cidr("192.168.1.128/25") == (ip_to_int("192.168.1.128"), 25)


@pytest.mark.parametrize("bad", ["10.0.0.5/24", "10.0.0.0/33", "10.0.0.0", "10.0.0.0/", "10.0.0.0/-1",
                                  "10.0.0.0/2/4", "10.0.0.0/x", "10.0.0.1/0", "300.0.0.0/8"])
def test_parse_cidr_rejects(bad):
    with pytest.raises(ValueError):
        parse_cidr(bad)


@pytest.mark.parametrize("hosts,prefix", [
    (1, 30), (2, 30), (3, 29), (5, 29), (6, 29), (7, 28), (14, 28), (15, 27),
    (100, 25), (126, 25), (127, 24), (254, 24), (255, 23), (65534, 16), (65535, 15),
])
def test_prefix_for_hosts(hosts, prefix):
    assert prefix_for_hosts(hosts) == prefix


@pytest.mark.parametrize("bad", [0, -4, 2.5, "8", True, 2 ** 32 - 1, 2 ** 40])
def test_prefix_for_hosts_rejects(bad):
    with pytest.raises(ValueError):
        prefix_for_hosts(bad)


def test_usable_range():
    assert usable_range("10.0.0.0/24") == ("10.0.0.1", "10.0.0.254")
    assert usable_range("10.0.0.8/29") == ("10.0.0.9", "10.0.0.14")
    assert usable_range("10.0.0.4/31") == ("10.0.0.4", "10.0.0.5")
    assert usable_range("10.0.0.9/32") == ("10.0.0.9", "10.0.0.9")
    assert usable_range("0.0.0.0/0") == ("0.0.0.1", "255.255.255.254")


def test_contains_and_overlaps():
    assert contains("10.0.0.0/24", "10.0.0.0")
    assert contains("10.0.0.0/24", "10.0.0.255")
    assert not contains("10.0.0.0/24", "10.0.1.0")
    assert not contains("10.0.0.128/25", "10.0.0.127")
    assert overlaps("10.0.0.0/24", "10.0.0.128/25")
    assert overlaps("10.0.0.128/25", "10.0.0.0/24")
    assert not overlaps("10.0.0.0/25", "10.0.0.128/25")
    assert not overlaps("10.0.0.0/24", "10.0.1.0/24")
    assert overlaps("10.0.0.7/32", "10.0.0.7/32")


def test_allocate_vlsm_basic():
    out = allocate("10.0.0.0/24", [("iot", 10), ("lan", 100), ("mgmt", 2), ("wifi", 50)])
    assert out == {
        "lan": "10.0.0.0/25",
        "wifi": "10.0.0.128/26",
        "iot": "10.0.0.192/28",
        "mgmt": "10.0.0.208/30",
    }
    assert unused_addresses("10.0.0.0/24", out) == 44


def test_allocate_same_size_ties_sorted_by_name_not_hosts():
    out = allocate("172.16.0.0/24", [("zeta", 6), ("x", 20), ("mid", 4), ("alpha", 5)])
    assert out == {
        "x": "172.16.0.0/27",
        "alpha": "172.16.0.32/29",
        "mid": "172.16.0.40/29",
        "zeta": "172.16.0.48/29",
    }


def test_allocate_exact_boundary_hosts_need_bigger_block():
    out = allocate("10.1.0.0/27", [("a", 6), ("b", 6), ("c", 6), ("d", 6)])
    assert sorted(out.values()) == ["10.1.0.0/29", "10.1.0.16/29", "10.1.0.24/29", "10.1.0.8/29"]
    assert unused_addresses("10.1.0.0/27", out) == 0
    # 7 hosts needs a /28 (16 addresses each): three of them are 48 addresses and do not fit in a /27
    with pytest.raises(ValueError):
        allocate("10.1.0.0/27", [("a", 7), ("b", 7), ("c", 7)])


def test_allocate_errors_and_empty():
    assert allocate("10.0.0.0/24", []) == {}
    assert unused_addresses("10.0.0.0/24", {}) == 256
    with pytest.raises(ValueError):
        allocate("10.0.0.0/24", [("a", 5), ("a", 6)])
    with pytest.raises(ValueError):
        allocate("10.0.0.0/24", [("a", 0)])
    with pytest.raises(ValueError):
        allocate("10.0.0.0/25", [("big", 200)])
    with pytest.raises(ValueError):
        allocate("10.0.0.0/29", [("a", 3), ("b", 3)])
    with pytest.raises(ValueError):
        allocate("10.0.0.3/24", [("a", 3)])


def test_allocate_parent_not_at_zero_is_aligned():
    out = allocate("192.168.4.0/22", [("big", 500), ("small", 20)])
    assert out == {"big": "192.168.4.0/23", "small": "192.168.6.0/27"}
    assert unused_addresses("192.168.4.0/22", out) == 1024 - 512 - 32
