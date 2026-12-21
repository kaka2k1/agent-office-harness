import pytest

from assettag import Registry, format_tag, parse_tag


def test_format_tag():
    assert format_tag("HN", "LAP", 42) == "HN-LAP-00042"
    assert format_tag("HCM", "MON", 99999) == "HCM-MON-99999"
    assert format_tag("HN", "LAP", 1) == "HN-LAP-00001"


@pytest.mark.parametrize("site,cls,n", [
    ("H", "LAP", 1), ("HNOI", "LAP", 1), ("hn", "LAP", 1), ("HN", "LA", 1), ("HN", "lap", 1),
    ("HN", "LAP", 0), ("HN", "LAP", 100000), ("HN", "LAP", "7"), ("H1", "LAP", 1), ("HN", "LAP", 1.0),
])
def test_format_tag_invalid(site, cls, n):
    with pytest.raises(ValueError):
        format_tag(site, cls, n)


def test_parse_tag_normalises():
    assert parse_tag("HN-LAP-00042") == ("HN", "LAP", 42)
    assert parse_tag("  hcm-mon-00007\n") == ("HCM", "MON", 7)
    assert parse_tag("Hn-Lap-99999") == ("HN", "LAP", 99999)


@pytest.mark.parametrize("bad", ["", "HN-LAP-0042", "HN-LAP-000042", "HN-LAP-00000", "HN_LAP_00042",
                                 "H-LAP-00042", "HN-LA-00042", "HN-LAP-0004x", "HN-LAP-00042-1"])
def test_parse_tag_invalid(bad):
    with pytest.raises(ValueError):
        parse_tag(bad)


def test_allocate_sequence_per_pair():
    r = Registry()
    assert r.allocate("HN", "LAP") == "HN-LAP-00001"
    assert r.allocate("HN", "LAP") == "HN-LAP-00002"
    assert r.allocate("hn", "mon") == "HN-MON-00001"
    assert r.allocate("HCM", "LAP") == "HCM-LAP-00001"
    assert r.allocate("HN", "LAP") == "HN-LAP-00003"


def test_retired_number_never_reused():
    r = Registry()
    a = r.allocate("HN", "LAP")
    b = r.allocate("HN", "LAP")
    c = r.allocate("HN", "LAP")
    r.retire(b)
    r.retire(c)
    assert r.allocate("HN", "LAP") == "HN-LAP-00004"
    r.retire(a)
    assert r.allocate("HN", "LAP") == "HN-LAP-00005"
    assert r.active() == ["HN-LAP-00004", "HN-LAP-00005"]


def test_register_existing_bumps_sequence():
    r = Registry()
    assert r.register_existing(" hn-lap-00010 ") == "HN-LAP-00010"
    assert r.allocate("HN", "LAP") == "HN-LAP-00011"
    with pytest.raises(ValueError):
        r.register_existing("HN-LAP-00010")
    r.retire("HN-LAP-00010")
    with pytest.raises(ValueError):
        r.register_existing("HN-LAP-00010")
    assert r.register_existing("HN-LAP-00003") == "HN-LAP-00003"
    assert r.allocate("HN", "LAP") == "HN-LAP-00012"


def test_retire_and_lookup():
    r = Registry()
    t = r.allocate("HN", "LAP")
    assert r.lookup(t.lower()) == "active"
    r.retire(t.lower())
    assert r.lookup(t) == "retired"
    assert r.lookup("HN-LAP-00099") is None
    with pytest.raises(ValueError):
        r.retire(t)
    with pytest.raises(KeyError):
        r.retire("HN-LAP-00099")
    with pytest.raises(ValueError):
        r.lookup("nonsense")


def test_find_gaps_ignores_retired():
    r = Registry()
    r.register_existing("HN-LAP-00002")
    r.register_existing("HN-LAP-00005")
    r.register_existing("HN-LAP-00006")
    r.retire("HN-LAP-00006")
    r.retire("HN-LAP-00002")
    assert r.find_gaps("HN", "LAP") == [1, 3, 4]
    assert r.find_gaps("hn", "lap") == [1, 3, 4]
    assert r.find_gaps("HN", "MON") == []
    r.allocate("HN", "LAP")
    assert r.find_gaps("HN", "LAP") == [1, 3, 4]


def test_active_filters_sorted():
    r = Registry()
    r.allocate("HN", "LAP")
    r.allocate("HCM", "LAP")
    r.allocate("HN", "MON")
    r.allocate("HN", "LAP")
    assert r.active() == ["HCM-LAP-00001", "HN-LAP-00001", "HN-LAP-00002", "HN-MON-00001"]
    assert r.active(site="hn") == ["HN-LAP-00001", "HN-LAP-00002", "HN-MON-00001"]
    assert r.active(cls="LAP") == ["HCM-LAP-00001", "HN-LAP-00001", "HN-LAP-00002"]
    assert r.active("HN", "MON") == ["HN-MON-00001"]


def test_counts_omit_empty_pairs():
    r = Registry()
    a = r.allocate("HN", "LAP")
    r.allocate("HN", "LAP")
    m = r.allocate("HN", "MON")
    r.retire(m)
    r.retire(a)
    assert r.counts() == {"HN-LAP": 1}


def test_allocate_overflow():
    r = Registry()
    r.register_existing("HN-LAP-99999")
    with pytest.raises(ValueError):
        r.allocate("HN", "LAP")
    assert r.allocate("HN", "MON") == "HN-MON-00001"
