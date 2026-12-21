import pytest

from ical import escape_text, unescape_text, fold, unfold, make_property


def test_escape_text():
    assert escape_text("a,b;c") == "a\\,b\\;c"
    assert escape_text("back\\slash") == "back\\\\slash"
    assert escape_text("l1\nl2") == "l1\\nl2"
    assert escape_text("l1\r\nl2\rl3") == "l1\\nl2\\nl3"
    assert escape_text("plain") == "plain"
    assert escape_text("") == ""


def test_unescape_text():
    assert unescape_text("a\\,b\\;c") == "a,b;c"
    assert unescape_text("l1\\nl2\\Nl3") == "l1\nl2\nl3"
    assert unescape_text("x\\\\y") == "x\\y"
    assert unescape_text("keep\\qthis") == "keepqthis"
    assert unescape_text("trailing\\") == "trailing\\"


def test_unescape_is_single_pass():
    assert unescape_text("\\\\n") == "\\n"
    assert unescape_text("\\\\\\n") == "\\\n"
    assert unescape_text("\\\\,") == "\\,"
    assert unescape_text("a\\\\\\\\b") == "a\\\\b"


def test_escape_unescape_roundtrip():
    for s in ["a,b;c\\n d\ne", "\\n", "\\\\", ";;,,", "end\\", "line\nbreak\\n"]:
        assert unescape_text(escape_text(s)) == s


def test_fold_short_line_unchanged():
    assert fold("A" * 75) == "A" * 75
    assert fold("") == ""
    assert fold("x" * 10, limit=10) == "x" * 10


def test_fold_ascii_lengths():
    assert fold("A" * 76) == "A" * 75 + "\r\n" + " A"
    out = fold("A" * 200).split("\r\n")
    assert [len(p) for p in out] == [75, 75, 52]
    assert out[0] == "A" * 75
    assert out[1] == " " + "A" * 74
    assert all(len(p.encode()) <= 75 for p in out)


def test_fold_small_limit():
    assert fold("abcdefghij", limit=5) == "abcde\r\n fghi\r\n j"
    with pytest.raises(ValueError):
        fold("abc", limit=4)


def test_fold_counts_octets_not_characters():
    s = "é" * 50
    out = fold(s).split("\r\n")
    assert out[0] == "é" * 37
    assert out[1] == " " + "é" * 13
    assert all(len(p.encode("utf-8")) <= 75 for p in out)
    assert unfold("\r\n".join(out)) == s


def test_fold_never_splits_multibyte_characters():
    s = "\U0001F600" * 30
    out = fold(s).split("\r\n")
    assert out[0] == "\U0001F600" * 18
    assert out[1] == " " + "\U0001F600" * 12
    assert all(len(p.encode("utf-8")) <= 75 for p in out)
    assert unfold(fold(s)) == s
    mixed = "ab€" * 40
    assert unfold(fold(mixed)) == mixed
    assert all(len(p.encode("utf-8")) <= 75 for p in fold(mixed).split("\r\n"))


def test_unfold():
    assert unfold("ab\r\n cd\r\n\tef") == "abcdef"
    assert unfold("ab\n cd") == "abcd"
    assert unfold("a\r\n  b") == "a b"
    assert unfold("a\r\nb") == "a\r\nb"
    assert unfold("no folding here") == "no folding here"


def test_make_property_basic():
    assert make_property("summary", "Hello, World;") == "SUMMARY:Hello\\, World\\;"
    assert make_property("Description", "l1\nl2") == "DESCRIPTION:l1\\nl2"
    assert make_property("summary", "x", {"lang": "en"}) == "SUMMARY;LANG=en:x"


def test_make_property_params_quoting_and_errors():
    assert make_property("attach", "x", {"altrep": "http://x/y"}) == 'ATTACH;ALTREP="http://x/y":x'
    assert make_property("x-note", "v", {"a": "1,2", "b": "plain"}) == 'X-NOTE;A="1,2";B=plain:v'
    with pytest.raises(ValueError):
        make_property("summary", "x", {"a": 'say "hi"'})
    with pytest.raises(ValueError):
        make_property("bad name", "x")
    with pytest.raises(ValueError):
        make_property("", "x")


def test_make_property_folds_long_value():
    out = make_property("description", "x" * 100)
    lines = out.split("\r\n")
    assert len(lines[0]) == 75
    assert all(len(p.encode()) <= 75 for p in lines)
    assert unfold(out) == "DESCRIPTION:" + "x" * 100
