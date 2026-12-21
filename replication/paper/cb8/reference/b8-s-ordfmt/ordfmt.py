"""English ordinal formatting: 1st, "twenty-first", "March 3rd, 2024", "last Friday of May 2024"."""
import datetime

_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
         "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_IRREGULAR = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth",
              "twelve": "twelfth"}
_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"]
_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _int(n):
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("int required")


def _suffix(n):
    n = abs(n)
    if 11 <= n % 100 <= 13:
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


def ordinal(n):
    _int(n)
    return "%d%s" % (n, _suffix(n))


def _below_1000(n):
    parts = []
    h, r = divmod(n, 100)
    if h:
        parts.append(_ONES[h] + " hundred")
    if r:
        if r < 20:
            parts.append(_ONES[r])
        else:
            t, u = divmod(r, 10)
            parts.append(_TENS[t] + ("-" + _ONES[u] if u else ""))
    return " ".join(parts)


def cardinal(n):
    _int(n)
    if not 0 <= n < 10 ** 6:
        raise ValueError("n out of range")
    if n == 0:
        return "zero"
    th, r = divmod(n, 1000)
    parts = []
    if th:
        parts.append(_below_1000(th) + " thousand")
    if r:
        parts.append(_below_1000(r))
    return " ".join(parts)


def _ordinal_word(w):
    if w in _IRREGULAR:
        return _IRREGULAR[w]
    if w == "zero":
        return "zeroth"
    if w.endswith("y"):
        return w[:-1] + "ieth"
    return w + "th"


def ordinal_words(n):
    words = cardinal(n)
    head, sep, last = words.rpartition(" ")
    if "-" in last:
        a, _, b = last.partition("-")
        last = a + "-" + _ordinal_word(b)
    else:
        last = _ordinal_word(last)
    return head + sep + last


def date_phrase(year, month, day):
    d = datetime.date(year, month, day)
    return "%s %s, %d" % (_MONTHS[d.month - 1], ordinal(d.day), d.year)


def nth_weekday_phrase(d):
    if not isinstance(d, datetime.date):
        raise TypeError("date required")
    nth = (d.day - 1) // 7 + 1
    nxt = d + datetime.timedelta(days=7)
    which = "last" if nxt.month != d.month else ordinal(nth)
    return "%s %s of %s %d" % (which, _DAYS[d.weekday()], _MONTHS[d.month - 1], d.year)
