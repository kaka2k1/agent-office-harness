from audience import audience_stats, dedupe, normalize_email, segment, send_list

SUBS = [
    {"email": " Ann@Example.com ", "name": "Ann", "tags": ["vip", "news"], "country": "vn"},
    {"email": "ann@example.com", "name": "Ann dup", "tags": [], "country": "US"},
    {"email": "bob@shop.io", "tags": ["news"], "country": "US"},
    {"email": "bad-address", "tags": ["vip"]},
    {"email": "cy@@x.com"},
    {"email": "dee@shop.io", "tags": ["news", "promo"], "country": "VN"},
    {"email": "eve@x.", "tags": ["news"]},
]


def test_normalize():
    assert normalize_email("  A@B.co ") == "a@b.co"
    for bad in ("a@b", "@b.co", "a@@b.co", "a@.co", "a@b.", None, 5):
        assert normalize_email(bad) is None


def test_dedupe_first_wins_and_input_untouched():
    out = dedupe(SUBS)
    assert [s["email"] for s in out] == ["ann@example.com", "bob@shop.io", "dee@shop.io"]
    assert out[0]["name"] == "Ann"
    assert SUBS[0]["email"] == " Ann@Example.com "


def test_segment_filters():
    assert [s["email"] for s in segment(SUBS, include_tags=["news"])] == ["ann@example.com", "bob@shop.io", "dee@shop.io"]
    assert send_list(SUBS, include_tags=["news", "promo"]) == ["dee@shop.io"]
    assert send_list(SUBS, exclude_tags=["vip"]) == ["bob@shop.io", "dee@shop.io"]
    assert send_list(SUBS, country="Vn") == ["ann@example.com", "dee@shop.io"]


def test_stats():
    st = audience_stats(SUBS)
    assert (st["rows"], st["invalid"], st["duplicates"], st["matched"]) == (7, 3, 1, 3)
    assert audience_stats(SUBS, country="US")["matched"] == 1
