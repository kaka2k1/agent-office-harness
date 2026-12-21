def _esc(ch):
    return "\\" + ch if ch.isdigit() and ch.isascii() or ch == "\\" else ch


def runs(s):
    out = []
    for ch in s:
        if out and out[-1][0] == ch:
            out[-1] = (ch, out[-1][1] + 1)
        else:
            out.append((ch, 1))
    return out


def encode(s):
    return "".join(str(n) + _esc(ch) for ch, n in runs(s))


def decode(s):
    out = []
    i, n = 0, len(s)
    while i < n:
        j = i
        while j < n and "0" <= s[j] <= "9":
            j += 1
        digits = s[i:j]
        if not digits or (len(digits) > 1 and digits[0] == "0") or int(digits) == 0:
            raise ValueError("bad count at %d" % i)
        if j >= n:
            raise ValueError("missing char")
        ch = s[j]
        if ch == "\\":
            j += 1
            if j >= n:
                raise ValueError("dangling escape")
            ch = s[j]
            if not (ch == "\\" or "0" <= ch <= "9"):
                raise ValueError("bad escape")
        out.append(ch * int(digits))
        i = j + 1
    return "".join(out)


def compress_ratio(s):
    if not s:
        return 1.0
    return len(encode(s)) / len(s)
