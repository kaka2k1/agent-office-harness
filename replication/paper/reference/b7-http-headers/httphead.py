"""Parsing of the head of an HTTP/1.x request."""
import re

_VERSION = re.compile(r"HTTP/([0-9])\.([0-9])\Z")
_METHOD = re.compile(r"[A-Z]+\Z")
_TOKEN = re.compile(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+\Z")
_DIGITS = re.compile(r"[0-9]+\Z")


def parse_head(text):
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode("latin-1")
    lines = text.replace("\r\n", "\n").split("\n")
    parts = lines[0].split(" ")
    if len(parts) != 3:
        raise ValueError("bad request line")
    method, target, version = parts
    if not _METHOD.match(method) or not target:
        raise ValueError("bad request line")
    m = _VERSION.match(version)
    if not m:
        raise ValueError("bad HTTP version")
    headers = []
    for line in lines[1:]:
        if line == "":
            break
        if line[0] in " \t":
            if not headers:
                raise ValueError("continuation before any header")
            piece = line.strip(" \t")
            name, value = headers[-1]
            if piece:
                value = value + " " + piece if value else piece
            headers[-1] = (name, value)
            continue
        idx = line.find(":")
        if idx <= 0:
            raise ValueError("bad header line: %r" % line)
        name = line[:idx]
        if not _TOKEN.match(name):
            raise ValueError("bad header name: %r" % name)
        headers.append((name, line[idx + 1:].strip(" \t")))
    return {"method": method, "target": target,
            "version": (int(m.group(1)), int(m.group(2))), "headers": headers}


def get(headers, name):
    wanted = name.lower()
    values = [v for k, v in headers if k.lower() == wanted]
    if not values:
        return None
    sep = "; " if wanted == "cookie" else ", "
    return sep.join(values)


def content_length(headers):
    values = [v for k, v in headers if k.lower() == "content-length"]
    if not values:
        return None
    seen = set()
    for value in values:
        for part in value.split(","):
            part = part.strip(" \t")
            if not _DIGITS.match(part):
                raise ValueError("bad Content-Length: %r" % part)
            seen.add(int(part))
    if len(seen) != 1:
        raise ValueError("conflicting Content-Length values")
    return seen.pop()


def accept_encodings(headers):
    raw = get(headers, "accept-encoding")
    if raw is None:
        return []
    items = []
    for idx, part in enumerate(raw.split(",")):
        part = part.strip(" \t")
        if not part:
            continue
        pieces = [p.strip() for p in part.split(";")]
        coding = pieces[0].lower()
        q = 1.0
        for param in pieces[1:]:
            if param.lower().startswith("q="):
                try:
                    q = float(param[2:])
                except ValueError:
                    raise ValueError("bad q value: %r" % param)
                if not 0 <= q <= 1:
                    raise ValueError("q out of range: %r" % param)
        if q > 0:
            items.append((-q, idx, coding))
    items.sort()
    return [coding for _, _, coding in items]


def keep_alive(version, headers):
    raw = get(headers, "connection") or ""
    tokens = {t.strip().lower() for t in raw.split(",") if t.strip()}
    if version >= (1, 1):
        return "close" not in tokens
    return "keep-alive" in tokens and "close" not in tokens
