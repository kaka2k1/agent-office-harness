DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
SCALES = ["", "nghìn", "triệu", "tỷ"]
LIMIT = 10 ** 12


def _group(n, top):
    h, t, u = n // 100, n // 10 % 10, n % 10
    parts = []
    spoken_hundreds = bool(h) or not top
    if spoken_hundreds:
        parts += [DIGITS[h], "trăm"]
    if t == 0:
        if u:
            if spoken_hundreds:
                parts.append("lẻ")
            parts.append(DIGITS[u])
    elif t == 1:
        parts.append("mười")
        if u:
            parts.append("lăm" if u == 5 else DIGITS[u])
    else:
        parts += [DIGITS[t], "mươi"]
        if u:
            parts.append({1: "mốt", 4: "tư", 5: "lăm"}.get(u, DIGITS[u]))
    return " ".join(parts)


def to_words(n):
    if abs(n) >= LIMIT:
        raise ValueError("number out of range")
    if n < 0:
        return "âm " + to_words(-n)
    if n == 0:
        return "không"
    groups = []
    while n:
        groups.append(n % 1000)
        n //= 1000
    parts = []
    for i in range(len(groups) - 1, -1, -1):
        g = groups[i]
        if g == 0:
            continue
        parts.append(_group(g, i == len(groups) - 1))
        if SCALES[i]:
            parts.append(SCALES[i])
    return " ".join(parts)


def format_vnd(n):
    sign = "-" if n < 0 else ""
    return "%s%s đ" % (sign, "{:,}".format(abs(n)).replace(",", "."))


def amount_in_words(n):
    s = to_words(n)
    return s[0].upper() + s[1:] + " đồng"
