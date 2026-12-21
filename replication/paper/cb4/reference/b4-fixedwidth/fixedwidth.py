"""Reader for legacy fixed-width record files."""

KINDS = ("str", "int", "cents", "date")


def validate_layout(schema):
    seen = set()
    spans = []
    for name, start, width, kind in schema:
        if name in seen:
            raise ValueError("duplicate field %r" % name)
        seen.add(name)
        if start < 0 or width < 1:
            raise ValueError("bad span for %r" % name)
        if kind not in KINDS:
            raise ValueError("bad kind for %r" % name)
        spans.append((start, start + width))
    spans.sort()
    for (s1, e1), (s2, e2) in zip(spans, spans[1:]):
        if s2 < e1:
            raise ValueError("overlapping fields")
    return max((e for _, e in spans), default=0)


def _parse_signed(text):
    text = text.strip()
    if not text:
        return None
    sign = 1
    if text[0] in "+-":
        if text[0] == "-":
            sign = -1
        text = text[1:]
    elif text[-1] == "-":
        sign = -1
        text = text[:-1]
    if not text.isdigit():
        raise ValueError("bad number %r" % text)
    return sign * int(text)


def _parse_date(text):
    text = text.strip()
    if not text or text == "00000000":
        return None
    if len(text) != 8 or not text.isdigit():
        raise ValueError("bad date %r" % text)
    return "%s-%s-%s" % (text[:4], text[4:6], text[6:])


def parse_record(line, schema):
    out = {}
    for name, start, width, kind in schema:
        raw = line[start:start + width]
        if kind == "str":
            out[name] = raw.strip()
        elif kind in ("int", "cents"):
            out[name] = _parse_signed(raw)
        else:
            out[name] = _parse_date(raw)
    return out


def parse_file(text, schema, skip_header=0):
    validate_layout(schema)
    lines = text.splitlines()[skip_header:]
    records = []
    for line in lines:
        if not line.strip():
            continue
        records.append(parse_record(line, schema))
    return records


def column_total(records, name):
    return sum(r[name] for r in records if r[name] is not None)
