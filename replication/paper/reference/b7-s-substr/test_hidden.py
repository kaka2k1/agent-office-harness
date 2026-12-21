import pytest

from substr import (count_non_overlapping, find_all, is_rotation, longest_common_prefix,
                    longest_repeated_substring, replace_n)


def test_find_all_overlapping_default():
    assert find_all("aaaa", "aa") == [0, 1, 2]
    assert find_all("abababa", "aba") == [0, 2, 4]
    assert find_all("abc", "d") == []
    assert find_all("", "a") == []


def test_find_all_non_overlapping():
    assert find_all("aaaa", "aa", overlapping=False) == [0, 2]
    assert find_all("aaaaa", "aa", overlapping=False) == [0, 2]
    assert find_all("abababa", "aba", overlapping=False) == [0, 4]
    assert find_all("xaxax", "x", overlapping=False) == [0, 2, 4]


def test_find_all_is_case_sensitive_and_unicode():
    assert find_all("Aa aA", "a") == [1, 3]
    assert find_all("đạđạđ", "đạ") == [0, 2]


def test_empty_pattern_raises():
    with pytest.raises(ValueError):
        find_all("abc", "")
    with pytest.raises(ValueError):
        count_non_overlapping("abc", "")
    with pytest.raises(ValueError):
        replace_n("abc", "", "x", 1)
    with pytest.raises(ValueError):
        replace_n("", "", "x", -1)


def test_count_non_overlapping():
    assert count_non_overlapping("aaaa", "aa") == 2
    assert count_non_overlapping("aaaaa", "aa") == 2
    assert count_non_overlapping("abcabcab", "abc") == 2
    assert count_non_overlapping("", "a") == 0


def test_replace_n_first_n():
    assert replace_n("a-a-a-a", "-", "+", 2) == "a+a+a-a"
    assert replace_n("a-a-a-a", "-", "+", 10) == "a+a+a+a"
    assert replace_n("a-a-a-a", "-", "+", 0) == "a-a-a-a"


def test_replace_n_negative_means_all():
    assert replace_n("a-a-a", "-", "+", -1) == "a+a+a"
    assert replace_n("a-a-a", "-", "+", -5) == "a+a+a"


def test_replace_n_non_overlapping_left_to_right_and_no_rescan():
    assert replace_n("aaaa", "aa", "b", -1) == "bb"
    assert replace_n("aaaaa", "aa", "b", 1) == "baaa"
    assert replace_n("aaa", "a", "aa", -1) == "aaaaaa"
    assert replace_n("abab", "ab", "abab", 1) == "ababab"
    assert replace_n("hello", "l", "", -1) == "heo"


def test_longest_common_prefix():
    assert longest_common_prefix(["flower", "flow", "flight"]) == "fl"
    assert longest_common_prefix(["dog", "racecar", "car"]) == ""
    assert longest_common_prefix(["same"]) == "same"
    assert longest_common_prefix([]) == ""
    assert longest_common_prefix(["abc", "abc", "abc"]) == "abc"
    assert longest_common_prefix(["", "abc"]) == ""
    assert longest_common_prefix(["inter", "interview", "internal", "int"]) == "int"


def test_longest_repeated_substring_overlap_allowed():
    assert longest_repeated_substring("banana") == "ana"
    assert longest_repeated_substring("aaaa") == "aaa"
    assert longest_repeated_substring("aaaaa") == "aaaa"


def test_longest_repeated_substring_ties_first_occurrence():
    assert longest_repeated_substring("abcabc") == "abc"
    assert longest_repeated_substring("xyabcyzabcd") == "abc"
    # "ab" and "cd" both repeat with length 2 ("ab" first occurs at 0, "cd" at 4): the earlier start wins
    assert longest_repeated_substring("abzzcdabcd") == "ab"
    assert longest_repeated_substring("cdzzabcdab") == "cd"
    assert longest_repeated_substring("abcdexyzab") == "ab"


def test_longest_repeated_substring_none():
    assert longest_repeated_substring("") == ""
    assert longest_repeated_substring("a") == ""
    assert longest_repeated_substring("abcdef") == ""


def test_is_rotation():
    assert is_rotation("abcde", "cdeab") is True
    assert is_rotation("abcde", "abced") is False
    assert is_rotation("abc", "abcd") is False
    assert is_rotation("", "") is True
    assert is_rotation("aab", "aba") is True
    assert is_rotation("a", "a") is True
