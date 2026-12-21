"""Ghi thuoc tinh iCalendar (RFC 5545): escape van ban, gap dong (folding) theo octet."""
import re

_NAME = re.compile(r"^[A-Za-z0-9-]+$")


def escape_text(s):
    """Escape van ban: backslash, dau cham phay, dau phay va xuong dong (LF/CRLF/CR) -> \\n."""
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    out = []
    for ch in s:
        if ch == "\\":
            out.append("\\\\")
        elif ch == ";":
            out.append("\\;")
        elif ch == ",":
            out.append("\\,")
        elif ch == "\n":
            out.append("\\n")
        else:
            out.append(ch)
    return "".join(out)


def unescape_text(s):
    """Nghich dao cua escape_text, doc mot luot tu trai sang phai."""
    out = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s):
            nxt = s[i + 1]
            out.append("\n" if nxt in "nN" else nxt)
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def fold(line, limit=75):
    """Gap dong dai hon limit octet (UTF-8); khong cat giua mot ky tu."""
    if limit < 5:
        raise ValueError("limit must be >= 5")
    if len(line.encode("utf-8")) <= limit:
        return line
    lines = []
    cur = ""
    cur_len = 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        if cur_len + n > limit:
            lines.append(cur)
            cur = " "
            cur_len = 1
        cur += ch
        cur_len += n
    lines.append(cur)
    return "\r\n".join(lines)


def unfold(text):
    """Bo CRLF (hoac LF) + mot dau cach/tab dung ngay sau no."""
    return re.sub(r"\r?\n[ \t]", "", text)


def make_property(name, value, params=None):
    """Tao dong 'TEN;THAMSO=GIATRI:gia_tri_escape' da gap dong."""
    if not _NAME.match(name):
        raise ValueError("bad property name")
    head = name.upper()
    for k, v in (params or {}).items():
        if not _NAME.match(k):
            raise ValueError("bad parameter name")
        if '"' in v:
            raise ValueError("quote in parameter value")
        if any(c in v for c in ";:,"):
            v = '"%s"' % v
        head += ";%s=%s" % (k.upper(), v)
    return fold(head + ":" + escape_text(value))
