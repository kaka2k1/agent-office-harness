"""Markdown table of contents builder."""


def _parse_heading(line):
    i = 0
    while i < len(line) and line[i] == "#":
        i += 1
    if not 1 <= i <= 6:
        return None
    rest = line[i:]
    if not rest or rest[0] not in " \t":
        return None
    title = rest.strip(" \t")
    # optional closing sequence of '#' preceded by whitespace
    j = len(title)
    while j > 0 and title[j - 1] == "#":
        j -= 1
    if j < len(title) and (j == 0 or title[j - 1] in " \t"):
        title = title[:j].rstrip(" \t")
    if not title:
        return None
    return i, title


def _slug(title):
    t = title.lower().strip()
    t = "".join(ch for ch in t if ch.isalnum() or ch in " -_")
    return t.replace(" ", "-")


def build_toc(markdown):
    entries = []
    counters = [0] * 6
    seen = {}
    fence = None
    for line in markdown.splitlines():
        stripped = line.lstrip(" ")
        if len(line) - len(stripped) <= 3 and stripped[:3] in ("```", "~~~"):
            ch = stripped[0]
            if fence is None:
                fence = ch
            elif fence == ch:
                fence = None
            continue
        if fence is not None:
            continue
        h = _parse_heading(line)
        if h is None:
            continue
        level, title = h
        counters[level - 1] += 1
        for k in range(level, 6):
            counters[k] = 0
        number = ".".join(str(c) for c in counters[:level])
        base = _slug(title)
        n = seen.get(base, 0)
        seen[base] = n + 1
        anchor = base if n == 0 else "%s-%d" % (base, n)
        entries.append({"level": level, "title": title, "number": number, "anchor": anchor})
    return entries


def render_toc(entries, max_level=6):
    shown = [e for e in entries if e["level"] <= max_level]
    if not shown:
        return ""
    base = min(e["level"] for e in shown)
    return "\n".join(
        "%s- [%s %s](#%s)" % ("  " * (e["level"] - base), e["number"], e["title"], e["anchor"]) for e in shown
    )
