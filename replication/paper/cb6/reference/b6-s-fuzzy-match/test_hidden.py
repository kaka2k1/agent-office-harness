import pytest

from fuzzy import best_match, distance, match_all, normalize, similarity


def test_distance_basic():
    assert distance("", "") == 0
    assert distance("abc", "") == 3
    assert distance("", "abcd") == 4
    assert distance("kitten", "sitting") == 3
    assert distance("flaw", "lawn") == 2
    assert distance("same", "same") == 0


def test_adjacent_transposition_costs_one():
    assert distance("ab", "ba") == 1
    assert distance("acme", "acem") == 1
    assert distance("recieve", "receive") == 1


def test_restricted_osa_not_unrestricted_damerau():
    # unrestricted Damerau-Levenshtein would give 2; OSA forbids editing a substring twice
    assert distance("ca", "abc") == 3
    assert distance("abc", "ca") == 3


def test_distance_is_symmetric():
    pairs = [("hanoi", "hanio"), ("saigon", "sai gon"), ("abcdef", "badcfe")]
    for a, b in pairs:
        assert distance(a, b) == distance(b, a)


def test_normalize():
    assert normalize("  Công  Ty  TNHH   ") == "cong ty tnhh"
    assert normalize("Đặng-Văn_Lâm & Co.") == "dang van lam co"
    assert normalize("Nguyễn Đình") == "nguyen dinh"
    assert normalize("A.B.C") == "a b c"
    assert normalize("...") == ""
    assert normalize("") == ""


def test_similarity_uses_normalized_text():
    assert similarity("Công Ty ABC", "cong ty abc") == 1.0
    assert similarity("", "") == 1.0
    assert similarity("!!!", "") == 1.0
    assert similarity("abcd", "abce") == pytest.approx(0.75)
    assert similarity("abc", "xyz") == 0.0
    assert similarity("ab", "abcd") == pytest.approx(0.5)


def test_best_match_returns_original_candidate_and_score():
    cands = ["Công ty Cổ phần ABC", "Công ty TNHH XYZ", "Đại lý Minh Phát"]
    r = best_match("cong ty co phan abc", cands)
    assert r[0] == "Công ty Cổ phần ABC"
    assert r[1] == pytest.approx(1.0)
    r = best_match("Dai ly Minh Phat 2", cands, threshold=0.8)
    assert r[0] == "Đại lý Minh Phát"
    assert r[1] == pytest.approx(1 - 2 / 18)


def test_threshold_inclusive_and_none_below():
    assert best_match("abcd", ["abce"], threshold=0.75)[0] == "abce"
    assert best_match("abcd", ["abce"], threshold=0.76) is None
    assert best_match("abcd", []) is None
    assert best_match("zzzz", ["abcd", "efgh"]) is None


def test_ties_go_to_earliest_candidate():
    r = best_match("abc", ["abd", "abe", "abf"], threshold=0.5)
    assert r[0] == "abd"
    # equal after normalisation: earliest wins
    r = best_match("hoa phat", ["Hòa Phát", "HOA PHAT"], threshold=0.9)
    assert r[0] == "Hòa Phát"
    assert r[1] == pytest.approx(1.0)


def test_match_all_and_validation():
    res = match_all(["acme corp", "totally different"], ["ACME Corp.", "Beta LLC"])
    assert res == {"acme corp": "ACME Corp.", "totally different": None}
    assert match_all([], ["a"]) == {}
    with pytest.raises(ValueError):
        best_match("a", ["a"], threshold=1.5)
    with pytest.raises(ValueError):
        best_match("a", ["a"], threshold=-0.1)
