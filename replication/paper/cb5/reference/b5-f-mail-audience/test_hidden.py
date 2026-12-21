import pytest

from audience import audience_stats, segment, send_list

SUBS = [
    {"email": "Ann@Shop.io", "tags": ["news", "vip"], "country": "VN"},
    {"email": "bob@shop.io", "tags": ["news"], "country": "US"},
    {"email": "cy@shop.io", "tags": ["promo"], "country": "VN"},
    {"email": "dee@spam.com", "tags": ["news"], "country": "VN"},
    {"email": "eve@mail.spam.com", "tags": ["news", "promo"], "country": "US"},
    {"email": "fay@x.org", "tags": []},
    {"email": "gus@x.org", "tags": ["vip"], "country": "vn"},
    {"email": "bob@SHOP.io", "tags": ["news"]},
    {"email": "broken", "tags": ["news"]},
    {"email": "hal@x.org", "tags": ["news"], "country": "VN"},
]


def test_defaults_unchanged():
    assert send_list(SUBS) == ["ann@shop.io", "bob@shop.io", "cy@shop.io", "dee@spam.com", "eve@mail.spam.com",
                               "fay@x.org", "gus@x.org", "hal@x.org"]
    assert send_list(SUBS, ["news"], ["vip"], "VN") == ["dee@spam.com", "hal@x.org"]
    s = audience_stats(SUBS)
    assert (s["rows"], s["invalid"], s["duplicates"], s["matched"]) == (10, 1, 1, 8)


def test_any_tags():
    assert send_list(SUBS, any_tags=["promo", "vip"]) == ["ann@shop.io", "cy@shop.io", "eve@mail.spam.com", "gus@x.org"]
    assert send_list(SUBS, any_tags=[]) == send_list(SUBS)
    assert send_list(SUBS, ["news"], (), None, ["vip", "promo"]) == ["ann@shop.io", "eve@mail.spam.com"]
    assert send_list(SUBS, exclude_tags=["vip"], any_tags=["news", "promo"], country="vn") == ["cy@shop.io", "dee@spam.com", "hal@x.org"]


def test_suppress_exact_and_case_insensitive():
    assert send_list(SUBS, suppress=[" BOB@shop.io ", "fay@x.org"]) == [
        "ann@shop.io", "cy@shop.io", "dee@spam.com", "eve@mail.spam.com", "gus@x.org", "hal@x.org"]
    assert send_list(SUBS, suppress=[]) == send_list(SUBS)
    assert send_list(SUBS, suppress=iter(["ANN@Shop.IO"]))[0] == "bob@shop.io"


def test_suppress_whole_domain_not_subdomains():
    out = send_list(SUBS, suppress=["@spam.com"])
    assert "dee@spam.com" not in out and "eve@mail.spam.com" in out
    out = send_list(SUBS, suppress=("@SHOP.IO", "@mail.spam.com"))
    assert out == ["dee@spam.com", "fay@x.org", "gus@x.org", "hal@x.org"]


def test_max_per_domain_keeps_first_in_order():
    assert send_list(SUBS, max_per_domain=1) == ["ann@shop.io", "dee@spam.com", "eve@mail.spam.com", "fay@x.org"]
    assert send_list(SUBS, max_per_domain=2) == ["ann@shop.io", "bob@shop.io", "dee@spam.com", "eve@mail.spam.com",
                                                 "fay@x.org", "gus@x.org"]
    assert send_list(SUBS, max_per_domain=10) == send_list(SUBS)


def test_cap_after_filters_and_suppress():
    # ann is suppressed, so she must not use the single slot of shop.io; the slot goes to bob
    assert send_list(SUBS, suppress=["ann@shop.io"], max_per_domain=1) == [
        "bob@shop.io", "dee@spam.com", "eve@mail.spam.com", "fay@x.org"]
    # tag filter first: only news subscribers compete for the slots
    assert send_list(SUBS, ["news"], max_per_domain=1, country="VN") == ["ann@shop.io", "dee@spam.com", "hal@x.org"]
    assert send_list(SUBS, any_tags=["promo"], max_per_domain=1) == ["cy@shop.io", "eve@mail.spam.com"]


def test_segment_returns_normalized_dicts():
    seg = segment(SUBS, suppress=["@spam.com", "@x.org"], max_per_domain=2)
    assert [s["email"] for s in seg] == ["ann@shop.io", "bob@shop.io", "eve@mail.spam.com"]
    assert seg[0]["tags"] == ["news", "vip"]
    assert SUBS[0]["email"] == "Ann@Shop.io"


def test_stats_new_keys():
    s = audience_stats(SUBS, ["news"], (), None, (), ["@spam.com"], 1)
    # unique valid news subscribers: ann bob dee eve hal; suppressed: dee; cap 1 per domain: bob capped
    assert s["rows"] == 10 and s["invalid"] == 1 and s["duplicates"] == 1
    assert s["suppressed"] == 1 and s["capped"] == 1
    assert s["matched"] == 3          # ann, eve, hal
    s2 = audience_stats(SUBS)
    assert s2["suppressed"] == 0 and s2["capped"] == 0 and s2["matched"] == 8


def test_stats_suppressed_counts_only_tag_survivors():
    s = audience_stats(SUBS, any_tags=["vip"], suppress=["cy@shop.io", "gus@x.org"])
    assert s["suppressed"] == 1 and s["matched"] == 1 and s["capped"] == 0
    s = audience_stats(SUBS, suppress=["@shop.io"], max_per_domain=1)
    assert s["suppressed"] == 3 and s["capped"] == 2 and s["matched"] == 3


def test_invalid_max_per_domain():
    for bad in (0, -1):
        with pytest.raises(ValueError):
            send_list(SUBS, max_per_domain=bad)
        with pytest.raises(ValueError):
            audience_stats(SUBS, max_per_domain=bad)
        with pytest.raises(ValueError):
            segment(SUBS, max_per_domain=bad)
