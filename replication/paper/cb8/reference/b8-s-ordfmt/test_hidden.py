import datetime

import pytest

from ordfmt import cardinal, date_phrase, nth_weekday_phrase, ordinal, ordinal_words


@pytest.mark.parametrize("n,text", [
    (0, "0th"), (1, "1st"), (2, "2nd"), (3, "3rd"), (4, "4th"), (9, "9th"), (10, "10th"), (11, "11th"),
    (12, "12th"), (13, "13th"), (14, "14th"), (20, "20th"), (21, "21st"), (22, "22nd"), (23, "23rd"),
    (100, "100th"), (101, "101st"), (102, "102nd"), (103, "103rd"), (111, "111th"), (112, "112th"), (113, "113th"),
    (121, "121st"), (211, "211th"), (1011, "1011th"), (1012, "1012th"), (1021, "1021st"), (1000000, "1000000th"),
])
def test_ordinal(n, text):
    assert ordinal(n) == text


def test_ordinal_negative_uses_absolute_value_for_suffix():
    assert ordinal(-1) == "-1st"
    assert ordinal(-2) == "-2nd"
    assert ordinal(-11) == "-11th"
    assert ordinal(-12) == "-12th"
    assert ordinal(-21) == "-21st"
    assert ordinal(-113) == "-113th"


def test_ordinal_type_errors():
    for bad in (1.0, "1", None, True):
        with pytest.raises(TypeError):
            ordinal(bad)
        with pytest.raises(TypeError):
            cardinal(bad)
        with pytest.raises(TypeError):
            ordinal_words(bad)


@pytest.mark.parametrize("n,text", [
    (0, "zero"), (7, "seven"), (13, "thirteen"), (20, "twenty"), (21, "twenty-one"), (40, "forty"),
    (99, "ninety-nine"), (100, "one hundred"), (101, "one hundred one"), (110, "one hundred ten"),
    (342, "three hundred forty-two"), (1000, "one thousand"), (1001, "one thousand one"),
    (12000, "twelve thousand"), (100000, "one hundred thousand"),
    (999999, "nine hundred ninety-nine thousand nine hundred ninety-nine"),
    (80080, "eighty thousand eighty"),
])
def test_cardinal(n, text):
    assert cardinal(n) == text


@pytest.mark.parametrize("n,text", [
    (0, "zeroth"), (1, "first"), (2, "second"), (3, "third"), (4, "fourth"), (5, "fifth"), (8, "eighth"),
    (9, "ninth"), (11, "eleventh"), (12, "twelfth"), (13, "thirteenth"), (19, "nineteenth"),
    (20, "twentieth"), (21, "twenty-first"), (22, "twenty-second"), (30, "thirtieth"), (40, "fortieth"),
    (58, "fifty-eighth"), (99, "ninety-ninth"), (80, "eightieth"),
])
def test_ordinal_words_small(n, text):
    assert ordinal_words(n) == text


@pytest.mark.parametrize("n,text", [
    (100, "one hundredth"), (101, "one hundred first"), (110, "one hundred tenth"), (112, "one hundred twelfth"),
    (120, "one hundred twentieth"), (1000, "one thousandth"), (1001, "one thousand first"),
    (21000, "twenty-one thousandth"), (100000, "one hundred thousandth"),
    (342, "three hundred forty-second"), (999999, "nine hundred ninety-nine thousand nine hundred ninety-ninth"),
    (200200, "two hundred thousand two hundredth"),
])
def test_ordinal_words_large(n, text):
    assert ordinal_words(n) == text


@pytest.mark.parametrize("bad", [-1, 1000000, 10 ** 9])
def test_words_out_of_range(bad):
    with pytest.raises(ValueError):
        cardinal(bad)
    with pytest.raises(ValueError):
        ordinal_words(bad)


def test_date_phrase():
    assert date_phrase(2024, 3, 3) == "March 3rd, 2024"
    assert date_phrase(2024, 1, 1) == "January 1st, 2024"
    assert date_phrase(2023, 12, 22) == "December 22nd, 2023"
    assert date_phrase(2024, 2, 29) == "February 29th, 2024"
    assert date_phrase(1999, 7, 11) == "July 11th, 1999"
    assert date_phrase(2024, 8, 31) == "August 31st, 2024"
    assert date_phrase(987, 5, 12) == "May 12th, 987"


def test_date_phrase_invalid_dates():
    for args in [(2023, 2, 29), (2024, 13, 1), (2024, 4, 31), (2024, 0, 5), (2024, 5, 0)]:
        with pytest.raises(ValueError):
            date_phrase(*args)


def test_nth_weekday_phrase_plain():
    assert nth_weekday_phrase(datetime.date(2024, 3, 1)) == "1st Friday of March 2024"
    assert nth_weekday_phrase(datetime.date(2024, 3, 12)) == "2nd Tuesday of March 2024"
    assert nth_weekday_phrase(datetime.date(2024, 3, 14)) == "2nd Thursday of March 2024"
    assert nth_weekday_phrase(datetime.date(2024, 3, 22)) == "4th Friday of March 2024"
    assert nth_weekday_phrase(datetime.date(2024, 5, 3)) == "1st Friday of May 2024"
    assert nth_weekday_phrase(datetime.date(2024, 5, 17)) == "3rd Friday of May 2024"


def test_nth_weekday_phrase_last_wins_over_fourth_and_fifth():
    # March 2024: Fridays are 1, 8, 15, 22, 29 -> the 29th is the 5th AND the last
    assert nth_weekday_phrase(datetime.date(2024, 3, 29)) == "last Friday of March 2024"
    # May 2024: Fridays 3, 10, 17, 24, 31 -> 31st is last; the 24th is the 4th Friday but not the last
    assert nth_weekday_phrase(datetime.date(2024, 5, 24)) == "4th Friday of May 2024"
    assert nth_weekday_phrase(datetime.date(2024, 5, 31)) == "last Friday of May 2024"
    # February 2023 (28 days): Tuesdays 7, 14, 21, 28 -> 28th is the 4th AND the last
    assert nth_weekday_phrase(datetime.date(2023, 2, 28)) == "last Tuesday of February 2023"
    assert nth_weekday_phrase(datetime.date(2023, 2, 21)) == "3rd Tuesday of February 2023"
    # a 4th occurrence that is also the last in a 30-day month
    assert nth_weekday_phrase(datetime.date(2024, 4, 25)) == "last Thursday of April 2024"
    assert nth_weekday_phrase(datetime.date(2024, 4, 18)) == "3rd Thursday of April 2024"


def test_nth_weekday_phrase_year_end_and_types():
    assert nth_weekday_phrase(datetime.date(2024, 12, 31)) == "last Tuesday of December 2024"
    assert nth_weekday_phrase(datetime.date(2024, 12, 24)) == "4th Tuesday of December 2024"
    assert nth_weekday_phrase(datetime.date(2024, 2, 29)) == "last Thursday of February 2024"
    assert nth_weekday_phrase(datetime.datetime(2024, 3, 22, 18, 30)) == "4th Friday of March 2024"
    for bad in ("2024-03-01", None, 20240301):
        with pytest.raises(TypeError):
            nth_weekday_phrase(bad)
