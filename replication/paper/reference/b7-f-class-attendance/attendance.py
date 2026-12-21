"""Class attendance statistics.

A record is {"student": str, "date": "YYYY-MM-DD", "status": "P" | "A" | "L" | "E"}
(present / absent / late / excused absence).
"""
from fractions import Fraction
import math

STATUSES = "PALE"


def _latest(records):
    """The last record for the same (student, date) wins (corrections)."""
    latest = {}
    for r in records:
        if r["status"] not in STATUSES:
            raise ValueError("bad status: %r" % (r["status"],))
        latest[(r["student"], r["date"])] = r["status"]
    return latest


def _by_student(records):
    """{student: [status, ...]} with statuses in date order."""
    grouped = {}
    for (student, date), status in sorted(_latest(records).items(), key=lambda kv: (kv[0][0], kv[0][1])):
        grouped.setdefault(student, []).append(status)
    return grouped


def _round1(x):
    return math.floor(Fraction(x) * 10 + Fraction(1, 2)) / 10


def _weight(late_weight):
    if not 0 <= late_weight <= 1:
        raise ValueError("late_weight must be within 0..1")
    return Fraction(str(late_weight))


def _rate(statuses, late_weight):
    counted = [s for s in statuses if s != "E"]
    if not counted:
        return None
    w = _weight(late_weight)
    present = counted.count("P") + counted.count("L") * w
    return _round1(present * 100 / len(counted))


def rate(records, student, late_weight=1):
    """Attendance percentage (a late counts as late_weight of a presence; excused sessions are left out),
    1 decimal, half up; None without counted sessions."""
    return _rate(_by_student(records).get(student, []), late_weight)


def summary(records, late_weight=1):
    out = {}
    for student, statuses in sorted(_by_student(records).items()):
        out[student] = {"P": statuses.count("P"), "A": statuses.count("A"), "L": statuses.count("L"),
                        "E": statuses.count("E"), "rate": _rate(statuses, late_weight)}
    return out


def below_threshold(records, threshold=80.0, late_weight=1, min_sessions=1):
    """Sorted students whose (rounded) rate is under threshold."""
    _weight(late_weight)
    out = []
    for student, statuses in _by_student(records).items():
        counted = sum(1 for s in statuses if s != "E")
        if counted == 0 or counted < min_sessions:
            continue
        if _rate(statuses, late_weight) < threshold:
            out.append(student)
    return sorted(out)


def longest_absence_run(records, student):
    """Longest run of consecutive absences (in date order); excused sessions are skipped, P/L end the run."""
    best = run = 0
    for status in _by_student(records).get(student, []):
        if status == "E":
            continue
        run = run + 1 if status == "A" else 0
        best = max(best, run)
    return best
