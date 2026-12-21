"""Doc file firmware Intel HEX (.hex) thanh cac doan bo nho."""
import string

_HEX = set(string.hexdigits)


def checksum(data):
    """Checksum Intel HEX: bu hai cua tong cac byte, lay 8 bit thap (0..255)."""
    return (-sum(data)) & 0xFF


def parse_line(line):
    """Phan tich mot record ':LLAAAATT<data>CC' thanh dict count/addr/type/data."""
    s = line.strip()
    if not s.startswith(":"):
        raise ValueError("missing colon")
    body = s[1:]
    if len(body) < 10 or len(body) % 2:
        raise ValueError("bad length")
    if any(c not in _HEX for c in body):
        raise ValueError("bad hex")
    raw = bytes.fromhex(body)
    count = raw[0]
    if len(raw) != count + 5:
        raise ValueError("length does not match count")
    if sum(raw) & 0xFF != 0:
        raise ValueError("bad checksum")
    return {
        "count": count,
        "addr": (raw[1] << 8) | raw[2],
        "type": raw[3],
        "data": bytes(raw[4:4 + count]),
    }


def load(text):
    """Tra ve list (dia_chi_bat_dau, bytes) da sap xep, gop cac doan lien tiep."""
    base = 0
    mem = {}
    eof = False
    for line in text.splitlines():
        if not line.strip():
            continue
        rec = parse_line(line)
        rtype = rec["type"]
        if rtype == 0:
            for i, b in enumerate(rec["data"]):
                mem[base + rec["addr"] + i] = b
        elif rtype == 1:
            eof = True
            break
        elif rtype == 2:
            if rec["count"] != 2:
                raise ValueError("bad segment record")
            base = int.from_bytes(rec["data"], "big") << 4
        elif rtype == 4:
            if rec["count"] != 2:
                raise ValueError("bad linear record")
            base = int.from_bytes(rec["data"], "big") << 16
        elif rtype in (3, 5):
            pass
        else:
            raise ValueError("unknown record type %d" % rtype)
    if not eof:
        raise ValueError("missing EOF record")
    segments = []
    for addr in sorted(mem):
        if segments and segments[-1][0] + len(segments[-1][1]) == addr:
            segments[-1][1].append(mem[addr])
        else:
            segments.append([addr, bytearray([mem[addr]])])
    return [(a, bytes(b)) for a, b in segments]


def to_image(segments, fill=0xFF):
    """Ghep cac doan thanh (dia_chi_dau, bytes) lien tuc, lap cho trong bang fill."""
    if not segments:
        return (0, b"")
    start = min(a for a, _ in segments)
    end = max(a + len(d) for a, d in segments)
    buf = bytearray([fill]) * (end - start)
    for a, d in segments:
        buf[a - start:a - start + len(d)] = d
    return (start, bytes(buf))
