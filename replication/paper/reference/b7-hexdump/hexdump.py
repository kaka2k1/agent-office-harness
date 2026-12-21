"""Canonical hexdump formatter and parser."""
import re

_HEX2 = re.compile(r"[0-9A-Fa-f]{2}\Z")


def _check(width, start):
    if not isinstance(width, int) or isinstance(width, bool) or width < 1:
        raise ValueError("width must be an int >= 1")
    if not isinstance(start, int) or isinstance(start, bool) or start < 0:
        raise ValueError("start must be an int >= 0")


def _ascii(chunk):
    return "".join(chr(b) if 0x20 <= b <= 0x7E else "." for b in chunk)


def _hex_part(chunk, width):
    cells = ["%02x" % b for b in chunk] + ["  "] * (width - len(chunk))
    out = []
    for i, cell in enumerate(cells):
        out.append(cell)
        if i != width - 1:
            out.append(" ")
            if i % 8 == 7:
                out.append(" ")
    return "".join(out)


def hexdump(data, width=16, start=0):
    _check(width, start)
    data = bytes(data)
    lines = []
    for pos in range(0, len(data), width):
        chunk = data[pos:pos + width]
        lines.append("%08x  %s  |%s|" % (start + pos, _hex_part(chunk, width), _ascii(chunk)))
    return "\n".join(lines)


def parse_hexdump(text):
    out = bytearray()
    first = None
    for raw in text.splitlines():
        if not raw.strip():
            continue
        head = raw.split("|", 1)[0]
        tokens = head.split()
        try:
            offset = int(tokens[0], 16)
        except (ValueError, IndexError):
            raise ValueError("bad offset in line: %r" % raw)
        if first is None:
            first = offset
        if offset != first + len(out):
            raise ValueError("offset mismatch in line: %r" % raw)
        for tok in tokens[1:]:
            if not _HEX2.match(tok):
                raise ValueError("bad byte token: %r" % tok)
            out.append(int(tok, 16))
    return bytes(out)
