"""Doc, dich thoi gian va ghi lai file phu de SRT."""
import re

_TIME = re.compile(r"^(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})$")


def parse_time(s):
    """'HH:MM:SS,mmm' -> so mili giay."""
    m = _TIME.match(s.strip())
    if not m:
        raise ValueError("bad time: %r" % (s,))
    h, mi, se, ms = (int(x) for x in m.groups())
    return ((h * 60 + mi) * 60 + se) * 1000 + ms


def format_time(ms):
    """So mili giay -> 'HH:MM:SS,mmm'."""
    if ms < 0:
        raise ValueError("negative time")
    secs, milli = divmod(ms, 1000)
    mins, sec = divmod(secs, 60)
    hours, minute = divmod(mins, 60)
    return "%02d:%02d:%02d,%03d" % (hours, minute, sec, milli)


def parse(text):
    """Tra ve list dict {index, start, end, text}."""
    text = text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")
    blocks = []
    block = []
    for line in text.split("\n"):
        if line.strip() == "":
            if block:
                blocks.append(block)
                block = []
        else:
            block.append(line)
    if block:
        blocks.append(block)
    cues = []
    for b in blocks:
        if len(b) < 2:
            raise ValueError("incomplete cue")
        try:
            index = int(b[0].strip())
        except ValueError:
            raise ValueError("bad index: %r" % (b[0],))
        parts = b[1].split("-->")
        if len(parts) != 2:
            raise ValueError("bad timing line")
        start = parse_time(parts[0])
        end = parse_time(parts[1])
        if end < start:
            raise ValueError("end before start")
        cues.append({"index": index, "start": start, "end": end, "text": "\n".join(b[2:])})
    return cues


def shift(cues, delta_ms):
    """Dich moi cue delta_ms; tra ve list moi, khong sua cues goc."""
    out = []
    for c in cues:
        end = c["end"] + delta_ms
        if end <= 0:
            continue
        start = max(0, c["start"] + delta_ms)
        out.append({"index": c["index"], "start": start, "end": end, "text": c["text"]})
    return out


def render(cues):
    """Ghi lai thanh van ban SRT, danh so lai tu 1."""
    blocks = []
    for i, c in enumerate(cues, 1):
        lines = [str(i), "%s --> %s" % (format_time(c["start"]), format_time(c["end"]))]
        if c["text"]:
            lines.append(c["text"])
        blocks.append("\n".join(lines))
    if not blocks:
        return ""
    return "\n\n".join(blocks) + "\n"
