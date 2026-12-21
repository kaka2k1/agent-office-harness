"""Podcast resume helpers.

episodes: list of (episode_id, length_seconds) tuples, in queue order.
positions: dict episode_id -> seconds already listened (missing = 0).
"""


def _check_speed(speed):
    if speed <= 0:
        raise ValueError("speed must be > 0")


def _check_rewind(rewind):
    if rewind < 0:
        raise ValueError("rewind must be >= 0")


def remaining(length, pos, speed=1.0):
    """Wall-clock seconds left at the given playback speed (never negative)."""
    _check_speed(speed)
    return max(0, length - pos) / speed


def is_finished(length, pos, tail=30):
    """An episode counts as finished when at most `tail` seconds of audio are left."""
    return max(0, length - pos) <= tail


def resume_point(length, pos, tail=30, rewind=0):
    """Where playback restarts: finished episodes start over, others continue."""
    _check_rewind(rewind)
    if is_finished(length, pos, tail):
        return 0
    return max(0, pos - rewind)


def unfinished(episodes, positions, tail=30):
    """Ids of the episodes that are not finished, in queue order."""
    out = []
    for eid, length in episodes:
        if not is_finished(length, positions.get(eid, 0), tail):
            out.append(eid)
    return out


def resume_plan(episodes, positions, tail=30, rewind=0):
    """[(episode_id, resume_position)] for every unfinished episode, in queue order."""
    _check_rewind(rewind)
    out = []
    for eid, length in episodes:
        pos = positions.get(eid, 0)
        if not is_finished(length, pos, tail):
            out.append((eid, resume_point(length, pos, tail, rewind)))
    return out


def queue_remaining(episodes, positions, tail=30, speed=1.0, rewind=0):
    """Total wall-clock seconds left over all unfinished episodes."""
    _check_speed(speed)
    _check_rewind(rewind)
    total = 0
    for eid, length in episodes:
        pos = positions.get(eid, 0)
        if not is_finished(length, pos, tail):
            total += remaining(length, resume_point(length, pos, tail, rewind), speed)
    return total


def fit_in_budget(episodes, positions, budget, tail=30, speed=1.0, rewind=0):
    """Ids of unfinished episodes that fit in `budget` wall-clock seconds.

    Walk the queue in order; take an episode when what is left of it fits in the
    budget still available, otherwise skip it and keep looking at later ones.
    """
    _check_speed(speed)
    _check_rewind(rewind)
    left = budget
    chosen = []
    for eid, length in episodes:
        pos = positions.get(eid, 0)
        if is_finished(length, pos, tail):
            continue
        need = remaining(length, resume_point(length, pos, tail, rewind), speed)
        if need <= left:
            chosen.append(eid)
            left -= need
    return chosen
