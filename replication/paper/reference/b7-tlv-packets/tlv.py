"""Minimal BER-like TLV codec for sensor packets."""


def _enc_len(n):
    if n < 0x80:
        return bytes([n])
    if n <= 0xFF:
        return bytes([0x81, n])
    if n <= 0xFFFF:
        return bytes([0x82]) + n.to_bytes(2, "big")
    raise ValueError("value too long")


def _encode_node(node):
    try:
        tag, value = node
    except (TypeError, ValueError):
        raise ValueError("node must be (tag, value)")
    if not isinstance(tag, int) or isinstance(tag, bool) or not 1 <= tag <= 255:
        raise ValueError("tag must be an int in 1..255")
    if tag & 0x20:
        if not isinstance(value, (list, tuple)):
            raise ValueError("constructed value must be a list")
        body = b"".join(_encode_node(child) for child in value)
    else:
        if not isinstance(value, (bytes, bytearray)):
            raise ValueError("primitive value must be bytes")
        body = bytes(value)
    return bytes([tag]) + _enc_len(len(body)) + body


def encode(nodes):
    return b"".join(_encode_node(n) for n in nodes)


def _read_len(data, i):
    if i >= len(data):
        raise ValueError("truncated length")
    first = data[i]
    i += 1
    if first < 0x80:
        return first, i
    if first == 0x81:
        size = 1
    elif first == 0x82:
        size = 2
    else:
        raise ValueError("unsupported length form")
    if i + size > len(data):
        raise ValueError("truncated length")
    n = int.from_bytes(data[i:i + size], "big")
    if (size == 1 and n < 0x80) or (size == 2 and n < 0x100):
        raise ValueError("non-minimal length")
    return n, i + size


def decode(data):
    data = bytes(data)
    nodes = []
    i = 0
    while i < len(data):
        tag = data[i]
        i += 1
        if tag == 0:
            continue
        n, i = _read_len(data, i)
        if i + n > len(data):
            raise ValueError("truncated value")
        value = data[i:i + n]
        i += n
        if tag & 0x20:
            nodes.append((tag, decode(value)))
        else:
            nodes.append((tag, value))
    return nodes


def find(nodes, path):
    current = nodes
    for depth, tag in enumerate(path):
        match = None
        for node in current:
            if node[0] == tag:
                match = node
                break
        if match is None:
            return None
        if depth == len(path) - 1:
            return match[1]
        if not isinstance(match[1], list):
            return None
        current = match[1]
    return None


def get_all(nodes, tag):
    return [value for t, value in nodes if t == tag]
