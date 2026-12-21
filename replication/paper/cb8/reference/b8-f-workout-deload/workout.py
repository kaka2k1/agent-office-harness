"""Strength workout plan helpers.

A plan is a list of exercises: {"name": str, "sets": int, "reps": int,
"weight": float (kg, 0 means bodyweight), "step": float (optional, kg added per week)}.
"""
import math

DEFAULT_STEP = 2.5


def _check_week(week, deload_every):
    if week < 1:
        raise ValueError("week must be >= 1")
    if deload_every is not None and deload_every < 2:
        raise ValueError("deload_every must be None or >= 2")


def is_deload(week, deload_every=None):
    _check_week(week, deload_every)
    return deload_every is not None and week % deload_every == 0


def _round_25(x):
    return math.floor(x / 2.5 + 0.5) * 2.5


def exercise_weight(ex, week=1, deload_every=None):
    """Weight in kg used in the given week."""
    _check_week(week, deload_every)
    base = ex["weight"]
    if base == 0:
        return 0
    step = ex.get("step", DEFAULT_STEP)
    if deload_every is None:
        return base + step * (week - 1)
    # working weeks among 1..week-1
    prior = (week - 1) - (week - 1) // deload_every
    if week % deload_every == 0:
        return _round_25(0.5 * (base + step * (prior - 1)))
    return base + step * prior


def _check(ex):
    if ex["sets"] < 1 or ex["reps"] < 1 or ex["weight"] < 0:
        raise ValueError("invalid exercise %r" % (ex.get("name"),))


def exercise_volume(ex, week=1, deload_every=None):
    """sets * reps * weight (kg); bodyweight exercises count 0."""
    _check(ex)
    return ex["sets"] * ex["reps"] * exercise_weight(ex, week, deload_every)


def session_volume(plan, week=1, deload_every=None):
    return sum(exercise_volume(ex, week, deload_every) for ex in plan)


def program_volume(plan, weeks, sessions_per_week=1, progressive=False, deload_every=None):
    """Total volume of `weeks` weeks of training, `sessions_per_week` sessions each.

    Flat (progressive=False): every week is the week-1 session. Progressive: week w uses
    the loads of week w (with deload weeks when deload_every is given).
    """
    if weeks < 0 or sessions_per_week < 0:
        raise ValueError("negative weeks or sessions")
    if deload_every is not None and deload_every < 2:
        raise ValueError("deload_every must be None or >= 2")
    total = 0
    for w in range(1, weeks + 1):
        if progressive:
            total += sessions_per_week * session_volume(plan, w, deload_every)
        else:
            total += sessions_per_week * session_volume(plan)
    return total


def format_exercise(ex, week=1, deload_every=None):
    """'Squat 3x5 @ 100.0kg' or 'Pull-up 3x8 @ bodyweight' (+ ' (deload)')."""
    w = exercise_weight(ex, week, deload_every)
    if w == 0:
        load = "bodyweight"
    else:
        load = "%.1fkg" % w
    line = "%s %dx%d @ %s" % (ex["name"], ex["sets"], ex["reps"], load)
    if is_deload(week, deload_every):
        line += " (deload)"
    return line


def format_session(plan, week=1, deload_every=None):
    return [format_exercise(ex, week, deload_every) for ex in plan]


def heaviest(plan):
    """Name of the exercise with the highest weight (first one on ties); None for an empty plan."""
    best = None
    for ex in plan:
        if best is None or ex["weight"] > best["weight"]:
            best = ex
    return best["name"] if best else None
