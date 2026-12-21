"""Dong khung SLIP (RFC 1055) cho du lieu cam bien qua cong noi tiep."""

END = 0xC0
ESC = 0xDB
ESC_END = 0xDC
ESC_ESC = 0xDD


def encode(payload):
    """Dong khung payload: END + du lieu da escape + END."""
    body = bytes(payload).replace(bytes([ESC]), bytes([ESC, ESC_ESC]))
    body = body.replace(bytes([END]), bytes([ESC, ESC_END]))
    return bytes([END]) + body + bytes([END])


class Decoder:
    """Bo giai khung SLIP theo luong: feed() co the duoc goi nhieu lan voi cac manh du lieu bat ky."""

    def __init__(self, max_len=None):
        self.max_len = max_len
        self.errors = 0
        self._buf = bytearray()
        self._esc = False
        self._bad = False

    def _reset(self):
        self._buf = bytearray()
        self._esc = False
        self._bad = False

    def feed(self, data):
        frames = []
        for b in data:
            if b == END:
                if self._esc:
                    self._bad = True
                if self._bad:
                    self.errors += 1
                elif self._buf:
                    frames.append(bytes(self._buf))
                self._reset()
                continue
            if self._bad:
                continue
            if self._esc:
                self._esc = False
                if b == ESC_END:
                    self._buf.append(END)
                elif b == ESC_ESC:
                    self._buf.append(ESC)
                else:
                    self._bad = True
                    self._buf = bytearray()
                    continue
            elif b == ESC:
                self._esc = True
                continue
            else:
                self._buf.append(b)
            if self.max_len is not None and len(self._buf) > self.max_len:
                self._bad = True
                self._buf = bytearray()
        return frames
