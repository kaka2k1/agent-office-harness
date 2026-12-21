import pytest

from anagrams import anagram_groups, is_anagram, largest_group, normalize


def test_normalize_sorted_letters():
    assert normalize("listen") == "eilnst"
    assert normalize("Silent") == "eilnst"
    assert normalize("") == ""


def test_normalize_ignores_non_alnum_and_accents():
    assert normalize("Dormitory!") == normalize("dirty room")
    assert normalize("Été") == "eet"
    assert normalize("tôi") == normalize("toi")
    assert normalize("A-1 b2") == "12ab"
    assert normalize("  ?! ") == ""


def test_is_anagram_basic():
    assert is_anagram("listen", "silent") is True
    assert is_anagram("Listen", "SILENT") is True
    assert is_anagram("evil", "vile") is True
    assert is_anagram("abc", "abd") is False
    assert is_anagram("abc", "abcc") is False


def test_word_is_not_anagram_of_itself():
    assert is_anagram("listen", "listen") is False
    assert is_anagram("Listen", "lISTEN") is False
    assert is_anagram("été", "ÉTÉ") is False


def test_is_anagram_empty_keys_false():
    assert is_anagram("", "") is False
    assert is_anagram("!!", "??") is False
    assert is_anagram("a b", "ba") is True


def test_groups_basic_order():
    words = ["tan", "eat", "tea", "ate", "nat", "bat", "ant"]
    # both groups have 3 words -> order of first appearance of the group
    assert anagram_groups(words) == [["tan", "nat", "ant"], ["eat", "tea", "ate"]]
    assert anagram_groups(["eat", "tan", "tea", "nat", "ate", "ant"]) == [["eat", "tea", "ate"], ["tan", "nat", "ant"]]


def test_groups_sorted_by_size_desc_then_first_appearance():
    words = ["ab", "ba", "xyz", "zyx", "yxz", "cd", "dc", "q"]
    assert anagram_groups(words) == [["xyz", "zyx", "yxz"], ["ab", "ba"], ["cd", "dc"]]


def test_singletons_dropped_unless_min_size_1():
    words = ["ab", "ba", "cat"]
    assert anagram_groups(words) == [["ab", "ba"]]
    assert anagram_groups(words, min_size=1) == [["ab", "ba"], ["cat"]]
    assert anagram_groups(words, min_size=3) == []


def test_exact_duplicates_kept_once_but_case_variants_kept():
    words = ["Listen", "listen", "Listen", "silent", "enlist"]
    assert anagram_groups(words) == [["Listen", "listen", "silent", "enlist"]]


def test_duplicates_do_not_form_a_group_alone():
    assert anagram_groups(["abc", "abc", "abc"]) == []


def test_words_without_letters_ignored():
    assert anagram_groups(["!!", "??", "", "a", "A"], min_size=1) == [["a", "A"]]
    assert anagram_groups(["!!", "??"], min_size=1) == []


def test_accents_and_punctuation_grouped():
    g = anagram_groups(["tôi", "oit", "x-y", "yx"])
    assert g == [["tôi", "oit"], ["x-y", "yx"]]
    assert anagram_groups(["Chó", "hoc", "Học", "choo"]) == [["Chó", "hoc", "Học"]]


def test_largest_group():
    assert largest_group([]) == []
    assert largest_group(["a"]) == ["a"]
    assert largest_group(["ab", "ba", "x", "yz", "zy", "yzz"]) == ["ab", "ba"]
    assert largest_group(["x", "y"]) == ["x"]
    assert largest_group(["!!"]) == []
