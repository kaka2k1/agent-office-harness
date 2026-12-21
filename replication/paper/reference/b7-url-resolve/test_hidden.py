import pytest

from urlresolve import normalize, recompose, remove_dot_segments, resolve, split_url

BASE = "http://a/b/c/d;p?q"

NORMAL = {
    "g:h": "g:h", "g": "http://a/b/c/g", "./g": "http://a/b/c/g", "g/": "http://a/b/c/g/",
    "/g": "http://a/g", "//g": "http://g", "?y": "http://a/b/c/d;p?y", "g?y": "http://a/b/c/g?y",
    "#s": "http://a/b/c/d;p?q#s", "g#s": "http://a/b/c/g#s", "g?y#s": "http://a/b/c/g?y#s",
    ";x": "http://a/b/c/;x", "g;x": "http://a/b/c/g;x", "g;x?y#s": "http://a/b/c/g;x?y#s",
    "": "http://a/b/c/d;p?q", ".": "http://a/b/c/", "./": "http://a/b/c/", "..": "http://a/b/",
    "../": "http://a/b/", "../g": "http://a/b/g", "../..": "http://a/", "../../": "http://a/",
    "../../g": "http://a/g",
}

ABNORMAL = {
    "../../../g": "http://a/g", "../../../../g": "http://a/g", "/./g": "http://a/g", "/../g": "http://a/g",
    "g.": "http://a/b/c/g.", ".g": "http://a/b/c/.g", "g..": "http://a/b/c/g..", "..g": "http://a/b/c/..g",
    "./../g": "http://a/b/g", "./g/.": "http://a/b/c/g/", "g/./h": "http://a/b/c/g/h",
    "g/../h": "http://a/b/c/h", "g;x=1/./y": "http://a/b/c/g;x=1/y", "g;x=1/../y": "http://a/b/c/y",
    "g?y/./x": "http://a/b/c/g?y/./x", "g?y/../x": "http://a/b/c/g?y/../x",
    "g#s/./x": "http://a/b/c/g#s/./x", "g#s/../x": "http://a/b/c/g#s/../x", "http:g": "http:g",
}


@pytest.mark.parametrize("ref,expected", sorted(NORMAL.items()))
def test_rfc_normal_examples(ref, expected):
    assert resolve(BASE, ref) == expected


@pytest.mark.parametrize("ref,expected", sorted(ABNORMAL.items()))
def test_rfc_abnormal_examples(ref, expected):
    assert resolve(BASE, ref) == expected


def test_split_url_components():
    assert split_url("http://a/b/c?q#f") == ("http", "a", "/b/c", "q", "f")
    assert split_url("http://a/p?") == ("http", "a", "/p", "", None)
    assert split_url("http://a/p#") == ("http", "a", "/p", None, "")
    assert split_url("file:///x") == ("file", "", "/x", None, None)
    assert split_url("mailto:x@y.z") == ("mailto", None, "x@y.z", None, None)
    assert split_url("//host") == (None, "host", "", None, None)
    assert split_url("../g?y#z") == (None, None, "../g", "y", "z")
    assert split_url("") == (None, None, "", None, None)
    assert split_url("?") == (None, None, "", "", None)


def test_recompose_roundtrip():
    for url in ("http://a/b/c?q#f", "http://a/p?", "http://a/p#", "file:///x", "mailto:x@y.z", "//h", "?", "#", "g?y",
                "http://a", ""):
        assert recompose(*split_url(url)) == url
    assert recompose(None, None, "p", None, None) == "p"
    assert recompose("s", "h", "", "", "") == "s://h?#"


def test_remove_dot_segments_examples():
    assert remove_dot_segments("/a/b/c/./../../g") == "/a/g"
    assert remove_dot_segments("mid/content=5/../6") == "mid/6"
    assert remove_dot_segments("/../g") == "/g"
    assert remove_dot_segments("/a/b/..") == "/a/"
    assert remove_dot_segments("/a/b/../") == "/a/"
    assert remove_dot_segments("/a/.") == "/a/"
    assert remove_dot_segments("/a/./b") == "/a/b"
    assert remove_dot_segments("/a/b/c/../../..") == "/"
    assert remove_dot_segments("/..") == "/"
    assert remove_dot_segments("/../..") == "/"
    assert remove_dot_segments("..") == ""
    assert remove_dot_segments(".") == ""
    assert remove_dot_segments("") == ""
    assert remove_dot_segments("/") == "/"
    assert remove_dot_segments("a/b/c") == "a/b/c"
    assert remove_dot_segments("/a//b/../c") == "/a//c"


def test_empty_base_path_with_authority():
    assert resolve("http://a", "g") == "http://a/g"
    assert resolve("http://a", "g/h?x#y") == "http://a/g/h?x#y"
    assert resolve("http://a", "?x") == "http://a?x"
    assert resolve("http://a", "") == "http://a"
    assert resolve("http://a", "../g") == "http://a/g"
    assert resolve("http://a?q", "#f") == "http://a?q#f"


def test_empty_query_is_kept():
    assert resolve(BASE, "?") == "http://a/b/c/d;p?"
    assert resolve(BASE, "g?") == "http://a/b/c/g?"
    assert resolve(BASE, "g?#") == "http://a/b/c/g?#"
    assert resolve("http://a/b?x", "#") == "http://a/b?x#"
    assert resolve("http://a/b?", "c") == "http://a/c"
    assert resolve("http://a/b?", "") == "http://a/b?"
    assert resolve("http://a/b?", "#f") == "http://a/b?#f"


def test_trailing_dot_segments_keep_slash():
    assert resolve("http://a/b/c/d", "..") == "http://a/b/"
    assert resolve("http://a/b/c/d", "../..") == "http://a/"
    assert resolve("http://a/b/c/d", "../../..") == "http://a/"
    assert resolve("http://a/b/c/d", "/x/y/..") == "http://a/x/"
    assert resolve("http://a/b/c/d", "/x/y/.") == "http://a/x/y/"
    assert resolve("http://a/b/c/d", "e/..") == "http://a/b/c/"


def test_ref_with_scheme_or_authority_removes_dots_in_path():
    assert resolve(BASE, "https://x.org/a/./b/../c?z=1/../2#f/./g") == "https://x.org/a/c?z=1/../2#f/./g"
    assert resolve(BASE, "//x.org/a/../b") == "http://x.org/b"
    assert resolve("https://a/b", "//x.org") == "https://x.org"
    assert resolve("https://a/b", "//x.org?k") == "https://x.org?k"
    assert resolve(BASE, "ftp://h") == "ftp://h"


def test_merge_with_base_without_slash_or_authority():
    assert resolve("urn:a:b", "c") == "urn:c"
    assert resolve("http://a/b/c/", "x") == "http://a/b/c/x"
    assert resolve("http://a/b", "x") == "http://a/x"
    assert resolve("http://a/b/c/d?q#frag", "e") == "http://a/b/c/e"


def test_normalize():
    assert normalize("HTTP://Example.COM:80/a/./b/../c") == "http://example.com/a/c"
    assert normalize("https://EXAMPLE.com:443") == "https://example.com/"
    assert normalize("http://h:8080/x") == "http://h:8080/x"
    assert normalize("http://h:180/x") == "http://h:180/x"
    assert normalize("https://h:80/x") == "https://h:80/x"
    assert normalize("http://h:443/x") == "http://h:443/x"
    assert normalize("http://h") == "http://h/"
    assert normalize("http://h?Q=A") == "http://h/?Q=A"
    assert normalize("http://h/A/%7E?X=Y#Frag") == "http://h/A/%7E?X=Y#Frag"
    assert normalize("http://h/p?#") == "http://h/p?#"
    assert normalize("mailto:Bob@X.com") == "mailto:Bob@X.com"
    assert normalize("/a/b/../c") == "/a/c"
