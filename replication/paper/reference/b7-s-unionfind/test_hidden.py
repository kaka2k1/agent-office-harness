import pytest

from accountmerge import UnionFind, group_accounts


def test_unionfind_basic():
    uf = UnionFind()
    assert uf.union("a", "b") is True
    assert uf.union("b", "a") is False
    assert uf.connected("a", "b") is True
    assert uf.connected("a", "c") is False
    assert uf.size("a") == 2
    assert uf.size("zz") == 1
    assert uf.count() == 3  # a-b, c, zz


def test_unionfind_transitive_and_count():
    uf = UnionFind()
    for x in range(6):
        uf.find(x)
    assert uf.count() == 6
    uf.union(0, 1)
    uf.union(2, 3)
    uf.union(1, 3)
    assert uf.connected(0, 2)
    assert uf.size(3) == 4
    assert uf.count() == 3
    assert uf.union(0, 2) is False
    assert uf.count() == 3


def test_unionfind_find_registers_unknown():
    uf = UnionFind()
    assert uf.count() == 0
    assert uf.find("x") == "x"
    assert uf.count() == 1
    assert uf.size("x") == 1


def test_find_is_stable_representative():
    uf = UnionFind()
    uf.union(1, 2)
    uf.union(3, 4)
    uf.union(2, 4)
    r = uf.find(1)
    assert all(uf.find(x) == r for x in (1, 2, 3, 4))


def test_simple_groups_sorted_by_first_email():
    recs = [("Bao", ["z@x.com"]), ("An", ["a@x.com", "a2@x.com"])]
    assert group_accounts(recs) == [
        {"name": "An", "emails": ["a2@x.com", "a@x.com"]},
        {"name": "Bao", "emails": ["z@x.com"]},
    ]


def test_shared_email_merges_even_with_different_names():
    recs = [("An", ["a@x.com"]), ("Anh", ["a@x.com", "b@x.com"])]
    assert group_accounts(recs) == [{"name": "An", "emails": ["a@x.com", "b@x.com"]}]


def test_transitive_merge():
    recs = [("A", ["a@x"]), ("B", ["b@x"]), ("C", ["c@x"]), ("D", ["a@x", "b@x"]), ("E", ["b@x", "c@x"])]
    assert group_accounts(recs) == [{"name": "A", "emails": ["a@x", "b@x", "c@x"]}]


def test_same_name_different_emails_not_merged():
    recs = [("An", ["a1@x"]), ("An", ["a2@x"])]
    out = group_accounts(recs)
    assert out == [{"name": "An", "emails": ["a1@x"]}, {"name": "An", "emails": ["a2@x"]}]


def test_emails_case_insensitive_and_stripped():
    recs = [("An", ["  A@X.com "]), ("Binh", ["a@x.COM", "B@x.com"])]
    assert group_accounts(recs) == [{"name": "An", "emails": ["a@x.com", "b@x.com"]}]


def test_name_is_that_of_earliest_record_in_input_order():
    recs = [("Zed", ["q@x"]), ("Amy", ["a@x"]), ("Bob", ["q@x", "a@x"])]
    assert group_accounts(recs) == [{"name": "Zed", "emails": ["a@x", "q@x"]}]


def test_records_without_valid_emails_come_last_in_input_order():
    recs = [("Nomail1", []), ("Zoe", ["z@x"]), ("Blank", ["  ", ""]), ("Amy", ["a@x"]), ("Nomail1", [])]
    out = group_accounts(recs)
    assert out == [
        {"name": "Amy", "emails": ["a@x"]},
        {"name": "Zoe", "emails": ["z@x"]},
        {"name": "Nomail1", "emails": []},
        {"name": "Blank", "emails": []},
        {"name": "Nomail1", "emails": []},
    ]


def test_duplicate_emails_inside_record_and_empty_input():
    assert group_accounts([]) == []
    assert group_accounts([("A", ["a@x", "a@x", "A@x"])]) == [{"name": "A", "emails": ["a@x"]}]


def test_input_not_mutated_and_large_chain():
    recs = [("n%d" % i, ["e%d@x" % i, "e%d@x" % (i + 1)]) for i in range(300)]
    snap = [(n, list(e)) for n, e in recs]
    out = group_accounts(recs)
    assert recs == snap
    assert len(out) == 1 and out[0]["name"] == "n0" and len(out[0]["emails"]) == 301
    assert out[0]["emails"] == sorted(out[0]["emails"])
