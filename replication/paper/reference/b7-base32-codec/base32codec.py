"""Base32 codec (RFC 4648) written by hand, without the base64 module."""

ALPHABETS = {
    "std": "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567",
    "hex": "0123456789ABCDEFGHIJKLMNOPQRSTUV",
}
_IGNORED = " \t\r\n-"
_VALID_REMAINDER = (0, 2, 4, 5, 7)


def _alphabet(name):
    try:
        return ALPHABETS[name]
    except (KeyError, TypeError):
        raise ValueError("unknown alphabet: %r" % (name,))


def b32encode(data, alphabet="std", pad=True):
    alpha = _alphabet(alphabet)
    out = []
    acc = 0
    nbits = 0
    for byte in bytes(data):
        acc = (acc << 8) | byte
        nbits += 8
        while nbits >= 5:
            nbits -= 5
            out.append(alpha[(acc >> nbits) & 31])
        acc &= (1 << nbits) - 1
    if nbits:
        out.append(alpha[(acc << (5 - nbits)) & 31])
    text = "".join(out)
    if pad:
        text += "=" * ((-len(text)) % 8)
    return text


def b32decode(text, alphabet="std"):
    alpha = _alphabet(alphabet)
    if not isinstance(text, str):
        raise ValueError("text must be a str")
    s = "".join(ch for ch in text if ch not in _IGNORED).upper()
    body = s.rstrip("=")
    npad = len(s) - len(body)
    if "=" in body:
        raise ValueError("'=' in the middle")
    rem = len(body) % 8
    if rem not in _VALID_REMAINDER:
        raise ValueError("invalid length")
    if npad:
        if len(s) % 8 != 0 or npad != (-len(body)) % 8:
            raise ValueError("wrong padding")
    lookup = {ch: i for i, ch in enumerate(alpha)}
    out = bytearray()
    acc = 0
    nbits = 0
    for ch in body:
        if ch not in lookup:
            raise ValueError("invalid character: %r" % ch)
        acc = (acc << 5) | lookup[ch]
        nbits += 5
        if nbits >= 8:
            nbits -= 8
            out.append((acc >> nbits) & 0xFF)
            acc &= (1 << nbits) - 1
    if acc != 0:
        raise ValueError("non-zero trailing bits")
    return bytes(out)
