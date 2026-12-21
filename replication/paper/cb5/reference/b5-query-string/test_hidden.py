from qs import unquote, parse, get, quote, build


def test_unquote_basic():
    assert unquote("a%20b") == "a b"
    assert unquote("a+b") == "a b"
    assert unquote("k=%E2%82%AC") == "k=€"
    assert unquote("caf%C3%A9") == "café"
    assert unquote("") == ""


def test_unquote_plus_vs_encoded_plus():
    assert unquote("a%2Bb") == "a+b"
    assert unquote("1%2B1+%3D+2") == "1+1 = 2"
    assert unquote("%2b") == "+"


def test_unquote_decodes_once():
    assert unquote("%2526") == "%26"
    assert unquote("%25") == "%"


def test_unquote_invalid_percent_left_literal():
    assert unquote("100%") == "100%"
    assert unquote("%4") == "%4"
    assert unquote("%zz") == "%zz"
    assert unquote("a%2") == "a%2"
    assert unquote("%%41") == "%A"


def test_parse_basic():
    assert parse("a=1&b=2") == {"a": ["1"], "b": ["2"]}
    assert parse("?a=1") == {"a": ["1"]}
    assert parse("") == {}
    assert parse("?") == {}


def test_parse_repeated_keys_keep_order():
    q = parse("tag=x&b=1&tag=y&tag=z")
    assert q == {"tag": ["x", "y", "z"], "b": ["1"]}
    assert list(q) == ["tag", "b"]
    assert parse("a=1&A=2") == {"a": ["1"], "A": ["2"]}


def test_parse_empty_pairs_and_missing_equals():
    assert parse("a=1&&b=2&") == {"a": ["1"], "b": ["2"]}
    assert parse("flag") == {"flag": [""]}
    assert parse("a=&b") == {"a": [""], "b": [""]}
    assert parse("=x&a=1") == {"a": ["1"]}
    assert parse("&=&") == {}


def test_parse_value_may_contain_equals():
    assert parse("expr=a=b=c") == {"expr": ["a=b=c"]}
    assert parse("token=abc==") == {"token": ["abc=="]}


def test_parse_decodes_names_and_values():
    assert parse("a+b=c+d") == {"a b": ["c d"]}
    assert parse("a%2Bb=1%2B2") == {"a+b": ["1+2"]}
    assert parse("q=%E2%82%AC5&q=100%") == {"q": ["€5", "100%"]}


def test_get():
    q = parse("a=1&a=2&b=")
    assert get(q, "a") == "1"
    assert get(q, "b") == ""
    assert get(q, "c") is None
    assert get(q, "c", "dflt") == "dflt"


def test_quote():
    assert quote("abc-._~XYZ019") == "abc-._~XYZ019"
    assert quote("a b") == "a%20b"
    assert quote("a+b&c=d") == "a%2Bb%26c%3Dd"
    assert quote("é") == "%C3%A9"
    assert quote("€") == "%E2%82%AC"
    assert quote("") == ""


def test_build():
    assert build({"a": 1, "b": "x y"}) == "a=1&b=x%20y"
    assert build({"tag": ["x", "y"], "n": 5}) == "tag=x&tag=y&n=5"
    assert build({}) == ""
    assert build({"a": None, "b": [], "c": ("p", "q")}) == "c=p&c=q"
    assert build({"ok": True, "no": False, "n": 0}) == "ok=true&no=false&n=0"
    assert build({"k e": "éé"}) == "k%20e=%C3%A9%C3%A9"


def test_build_parse_roundtrip():
    params = {"q": ["a+b", "100%", "€"], "n": ["1"]}
    assert parse(build(params)) == params
