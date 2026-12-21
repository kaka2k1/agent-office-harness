"""Doc bang markdown (khong dung thu vien ngoai)."""
import re

_SEP_CELL = re.compile(r"^:?-+:?$")


def _split_row(line):
    line = line.strip()
    cells = []
    cur = []
    i = 0
    n = len(line)
    ended_with_sep = False
    while i < n:
        ch = line[i]
        if ch == "\\" and i + 1 < n and line[i + 1] == "|":
            cur.append("|")
            i += 2
            ended_with_sep = False
            continue
        if ch == "|":
            cells.append("".join(cur))
            cur = []
            ended_with_sep = True
        else:
            cur.append(ch)
            ended_with_sep = False
        i += 1
    cells.append("".join(cur))
    if line.startswith("|"):
        cells = cells[1:]
    if ended_with_sep and cells:
        cells = cells[:-1]
    return [c.strip() for c in cells]


def _is_separator(line):
    cells = _split_row(line)
    return bool(cells) and all(_SEP_CELL.match(c) for c in cells)


def _align(cell):
    left, right = cell.startswith(":"), cell.endswith(":")
    if left and right and len(cell) > 1:
        return "center"
    if left:
        return "left"
    if right:
        return "right"
    return None


def _build(lines):
    headers = _split_row(lines[0])
    if not _is_separator(lines[1]):
        raise ValueError("second line is not a separator row")
    sep = _split_row(lines[1])
    if len(sep) != len(headers):
        raise ValueError("separator column count differs from header")
    width = len(headers)
    rows = []
    for line in lines[2:]:
        cells = _split_row(line)
        cells = (cells + [""] * width)[:width]
        rows.append(cells)
    return {"headers": headers, "align": [_align(c) for c in sep], "rows": rows}


def parse_table(text):
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) < 2:
        raise ValueError("need header and separator rows")
    return _build(lines)


def extract_tables(text):
    lines = text.splitlines()
    tables = []
    in_fence = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            i += 1
            continue
        if in_fence:
            i += 1
            continue
        if ("|" in line and i + 1 < len(lines) and _is_separator(lines[i + 1])
                and len(_split_row(lines[i + 1])) == len(_split_row(line))):
            j = i + 2
            while j < len(lines) and lines[j].strip() and "|" in lines[j]:
                j += 1
            tables.append(_build(lines[i:j]))
            i = j
            continue
        i += 1
    return tables


def to_records(table):
    names = []
    for idx, h in enumerate(table["headers"], 1):
        names.append(h if h else "col%d" % idx)
    seen = {}
    final = []
    for name in names:
        seen[name] = seen.get(name, 0) + 1
        final.append(name if seen[name] == 1 else "%s_%d" % (name, seen[name]))
    return [dict(zip(final, row)) for row in table["rows"]]
