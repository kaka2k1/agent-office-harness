import pytest

from int_ranges import compress, contains, expand, merge


@pytest.mark.parametrize("nums,exp", [
    ([], ""),
    ([5], "5"),
    ([1, 2, 3], "1-3"),
    ([1, 2, 3, 5, 7, 8, 9], "1-3,5,7-9"),
    ([4, 5], "4,5"),
    ([4, 5, 6], "4-6"),
    ([9, 7, 8, 1, 3, 2, 20], "1-3,7-9,20"),
    ([1, 3, 5], "1,3,5"),
])
def test_compress_default(nums, exp):
    assert compress(nums) == exp


def test_compress_pairs_are_not_ranges():
    assert compress([1, 2, 10, 11, 12, 20, 21]) == "1,2,10-12,20,21"


def test_compress_duplicates_removed():
    assert compress([1, 1, 2, 2, 3, 3]) == "1-3"
    assert compress([7, 7, 7]) == "7"
    assert compress([3, 3, 5, 5, 4]) == "3-5"


def test_compress_min_run():
    assert compress([1, 2, 5, 6, 7], min_run=2) == "1-2,5-7"
    assert compress([1, 2, 3, 4], min_run=5) == "1,2,3,4"
    assert compress(range(1, 6), min_run=5) == "1-5"
    for bad in (1, 0, -3):
        with pytest.raises(ValueError):
            compress([1, 2], min_run=bad)


def test_compress_negative_numbers():
    assert compress([-3, -2, -1]) == "-3--1"
    assert compress([-2, -1, 0, 1, 2]) == "-2-2"
    assert compress([-5, -4, 0]) == "-5,-4,0"


def test_compress_accepts_any_iterable():
    assert compress(iter([3, 1, 2])) == "1-3"
    assert compress({10, 11, 12}) == "10-12"


def test_expand_inclusive_both_ends():
    assert expand("1-3") == [1, 2, 3]
    assert expand("1-3,5,7-9") == [1, 2, 3, 5, 7, 8, 9]
    assert expand("5-5") == [5]
    assert expand(" 1 - 3".replace(" - ", "-")) == [1, 2, 3]


def test_expand_sorted_unique_and_spaces():
    assert expand("9, 1-3 ,2-4, 3") == [1, 2, 3, 4, 9]
    assert expand("") == []
    assert expand("   ") == []


def test_expand_negative():
    assert expand("-3--1") == [-3, -2, -1]
    assert expand("-2-2") == [-2, -1, 0, 1, 2]
    assert expand("-1,-5") == [-5, -1]


@pytest.mark.parametrize("text", ["1,,2", "1,", ",1", "a", "1-", "1--", "5-3", "1-2-3", "1.5", "--1"])
def test_expand_invalid(text):
    with pytest.raises(ValueError):
        expand(text)


def test_expand_limit():
    assert len(expand("1-100", limit=100)) == 100
    with pytest.raises(ValueError):
        expand("1-101", limit=100)
    with pytest.raises(ValueError):
        expand("1-999999999")
    assert expand("1-100,50-100", limit=100) == list(range(1, 101))


def test_contains_without_expanding():
    assert contains("1-999999999", 500000000) is True
    assert contains("1-999999999", 0) is False
    assert contains("1-3,7", 3) is True
    assert contains("1-3,7", 4) is False
    assert contains("1-3,7", 7) is True
    assert contains("-3--1", -2) is True
    assert contains("", 1) is False
    with pytest.raises(ValueError):
        contains("5-3", 4)


def test_merge():
    assert merge("1-3", "4-6") == "1-6"
    assert merge("1,2", "2,3") == "1-3"
    assert merge("10-12", "1") == "1,10-12"
    assert merge("", "") == ""
