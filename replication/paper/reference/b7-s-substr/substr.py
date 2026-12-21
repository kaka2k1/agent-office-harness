def find_all(text, pat, overlapping=True):
    if pat == "":
        raise ValueError("empty pattern")
    out = []
    i = text.find(pat)
    while i != -1:
        out.append(i)
        i = text.find(pat, i + (1 if overlapping else len(pat)))
    return out


def count_non_overlapping(text, pat):
    return len(find_all(text, pat, overlapping=False))


def replace_n(text, pat, repl, n):
    if pat == "":
        raise ValueError("empty pattern")
    if n < 0:
        return text.replace(pat, repl)
    return text.replace(pat, repl, n)


def longest_common_prefix(strs):
    if not strs:
        return ""
    first = min(strs)
    last = max(strs)
    i = 0
    while i < len(first) and first[i] == last[i]:
        i += 1
    return first[:i]


def longest_repeated_substring(s):
    for length in range(len(s) - 1, 0, -1):
        for i in range(len(s) - length + 1):
            if s.find(s[i:i + length], i + 1) != -1:
                return s[i:i + length]
    return ""


def is_rotation(a, b):
    return len(a) == len(b) and b in a + a
