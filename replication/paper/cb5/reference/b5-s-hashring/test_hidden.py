import pytest

from hashring import HashRing, hash_key


def test_hash_key_values():
    import hashlib
    assert hash_key("abc") == int(hashlib.md5(b"abc").hexdigest()[:8], 16)
    assert hash_key("abc") == 0x90015098
    assert hash_key("") == 0xd41d8cd9


def test_empty_ring_and_validation():
    r = HashRing(4)
    with pytest.raises(LookupError):
        r.get_node("x")
    with pytest.raises(LookupError):
        r.get_nodes("x", 2)
    with pytest.raises(ValueError):
        r.add_node("")
    with pytest.raises(ValueError):
        r.add_node("a", 0)
    with pytest.raises(ValueError):
        r.add_node("a", True)
    r.add_node("a")
    with pytest.raises(ValueError):
        r.add_node("a")
    with pytest.raises(KeyError):
        r.remove_node("zzz")
    with pytest.raises(ValueError):
        HashRing(0)
    with pytest.raises(ValueError):
        r.get_nodes("k", 0)


def test_point_count_and_nodes_sorted():
    r = HashRing(10)
    r.add_node("zeta")
    r.add_node("alpha", 3)
    assert len(r) == 40
    assert r.nodes() == ["alpha", "zeta"]
    r.remove_node("alpha")
    assert len(r) == 10 and r.nodes() == ["zeta"]


def test_single_node_owns_everything():
    r = HashRing(5)
    r.add_node("only")
    for i in range(50):
        assert r.get_node("k%d" % i) == "only"
    assert r.get_nodes("k1", 3) == ["only"]


def test_lookup_matches_definition_vnodes1():
    r = HashRing(1)
    names = ["n1", "n2", "n3", "n4"]
    for n in names:
        r.add_node(n)
    pts = sorted((hash_key(n + "#0"), n) for n in names)
    for i in range(300):
        key = "key-%d" % i
        h = hash_key(key)
        expected = next((n for p, n in pts if p >= h), pts[0][1])
        assert r.get_node(key) == expected


def test_wraparound_goes_to_smallest_point():
    r = HashRing(1)
    for n in ["n1", "n2", "n3"]:
        r.add_node(n)
    pts = sorted((hash_key(n + "#0"), n) for n in ["n1", "n2", "n3"])
    top = pts[-1][0]
    wrapped = [k for k in ("w%d" % i for i in range(20000)) if hash_key(k) > top]
    assert wrapped, "need a key past the last point"
    for k in wrapped[:5]:
        assert r.get_node(k) == pts[0][1]


def test_exact_position_is_owned_by_that_point():
    # a key whose hash equals a point's position belongs to that very point (>=, not >)
    r = HashRing(1)
    for n in ["p", "q", "r"]:
        r.add_node(n)

    # search a key string equal to a point label: its hash is exactly that point position
    owner_of_label = {n + "#0": n for n in ["p", "q", "r"]}
    for label, n in owner_of_label.items():
        assert r.get_node(label) == n


def test_removal_only_moves_keys_of_removed_node():
    r = HashRing(30)
    for n in ["a", "b", "c", "d"]:
        r.add_node(n)
    keys = ["user-%d" % i for i in range(400)]
    before = {k: r.get_node(k) for k in keys}
    r.remove_node("c")
    for k in keys:
        if before[k] != "c":
            assert r.get_node(k) == before[k]
        else:
            assert r.get_node(k) != "c"


def test_weight_scales_share():
    r = HashRing(60)
    r.add_node("small", 1)
    r.add_node("big", 4)
    counts = {"small": 0, "big": 0}
    for i in range(2000):
        counts[r.get_node("item-%d" % i)] += 1
    assert counts["big"] > 2 * counts["small"]


def test_get_nodes_distinct_clockwise_order():
    r = HashRing(20)
    for n in ["a", "b", "c", "d"]:
        r.add_node(n)
    for i in range(100):
        key = "k%d" % i
        got = r.get_nodes(key, 3)
        assert len(got) == 3 and len(set(got)) == 3
        assert got[0] == r.get_node(key)
    assert sorted(r.get_nodes("k", 10)) == ["a", "b", "c", "d"]
    assert len(r.get_nodes("k", 4)) == 4


def test_get_nodes_replica_order_walks_ring():
    r = HashRing(1)
    names = ["n1", "n2", "n3", "n4", "n5"]
    for n in names:
        r.add_node(n)
    pts = sorted((hash_key(n + "#0"), n) for n in names)
    order = [n for _, n in pts]
    for i in range(100):
        key = "kk%d" % i
        h = hash_key(key)
        start = next((j for j, (p, _) in enumerate(pts) if p >= h), 0)
        expect = [order[(start + j) % 5] for j in range(3)]
        assert r.get_nodes(key, 3) == expect
