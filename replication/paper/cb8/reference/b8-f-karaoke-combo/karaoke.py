"""Karaoke scoring. Pitch is in semitones (float), timing offset in milliseconds."""

PERFECT_MAX = 0.5      # |sung - target| up to this many semitones: perfect
GOOD_MAX = 1.5
OK_MAX = 3.0
BASE = {"perfect": 100, "good": 60, "ok": 30}
HALF_WINDOW_MS = 100   # |offset| above this: half points
MISS_WINDOW_MS = 300   # |offset| above this: miss
SCALE = {"easy": 1.5, "normal": 1.0, "hard": 0.5}
MAX_MULT = 4
NOTES_PER_LEVEL = 4


def _scale(difficulty):
    if difficulty not in SCALE:
        raise ValueError("unknown difficulty %r" % (difficulty,))
    return SCALE[difficulty]


def multiplier(streak):
    """Combo multiplier of a note that is number `streak` in a row of scoring notes."""
    if streak < 1:
        return 1
    return min(1 + (streak - 1) // NOTES_PER_LEVEL, MAX_MULT)


def note_score(sung, target, offset_ms=0, difficulty="normal"):
    """(points, label) of one note; label is perfect / good / ok / miss."""
    k = _scale(difficulty)
    if sung is None:
        return 0, "miss"
    diff = abs(sung - target)
    if diff <= PERFECT_MAX * k:
        label = "perfect"
    elif diff <= GOOD_MAX * k:
        label = "good"
    elif diff <= OK_MAX * k:
        label = "ok"
    else:
        return 0, "miss"
    off = abs(offset_ms)
    if off > MISS_WINDOW_MS:
        return 0, "miss"
    points = BASE[label]
    if off > HALF_WINDOW_MS:
        points //= 2
    return points, label


def _scored(notes, difficulty, combo):
    """[(label, points, mult)] per note."""
    _scale(difficulty)
    out = []
    streak = 0
    for sung, target, off in notes:
        p, label = note_score(sung, target, off, difficulty)
        if p > 0:
            streak += 1
        else:
            streak = 0
        mult = multiplier(streak) if combo and p > 0 else 1
        out.append((label, p * mult, mult))
    return out


def session_score(notes, difficulty="normal", combo=False):
    """notes: list of (sung, target, offset_ms)."""
    rows = _scored(notes, difficulty, combo)
    points = sum(r[1] for r in rows)
    misses = sum(1 for r in rows if r[0] == "miss")
    if combo:
        max_points = sum(100 * multiplier(i + 1) for i in range(len(notes)))
    else:
        max_points = 100 * len(notes)
    percent = points * 100 // max_points if max_points else 0
    return {"points": points, "max_points": max_points, "percent": percent, "misses": misses}


def grade(percent):
    if percent >= 90:
        return "S"
    if percent >= 75:
        return "A"
    if percent >= 50:
        return "B"
    return "C"


def report(notes, difficulty="normal", combo=False):
    """One line per note ('01 perfect 100', '05 ok 60 (x2)') and a Total line."""
    lines = []
    for i, (label, p, mult) in enumerate(_scored(notes, difficulty, combo)):
        line = "%02d %s %d" % (i + 1, label, p)
        if mult > 1:
            line += " (x%d)" % mult
        lines.append(line)
    s = session_score(notes, difficulty, combo)
    lines.append("Total %d/%d (%d%%) grade %s" % (s["points"], s["max_points"], s["percent"], grade(s["percent"])))
    return lines
