"""Playlist timing helpers."""


class Track:
    def __init__(self, title, artist, seconds):
        if not isinstance(seconds, int) or seconds <= 0:
            raise ValueError("seconds must be a positive int")
        self.title = title
        self.artist = artist
        self.seconds = seconds

    def __repr__(self):
        return "Track(%r, %r, %d)" % (self.title, self.artist, self.seconds)


def fmt_time(sec):
    """m:ss below one hour, h:mm:ss from one hour up."""
    if sec < 0:
        raise ValueError("negative time")
    h, rest = divmod(sec, 3600)
    m, s = divmod(rest, 60)
    if h:
        return "%d:%02d:%02d" % (h, m, s)
    return "%d:%02d" % (m, s)


def _overlaps(tracks, crossfade):
    if crossfade < 0:
        raise ValueError("crossfade must be >= 0")
    return [min(crossfade, a.seconds, b.seconds) for a, b in zip(tracks, tracks[1:])]


def total_duration(tracks, crossfade=0):
    return sum(t.seconds for t in tracks) - sum(_overlaps(tracks, crossfade))


def start_times(tracks, crossfade=0):
    ov = _overlaps(tracks, crossfade)
    out = []
    pos = 0
    for i, t in enumerate(tracks):
        out.append(pos)
        pos += t.seconds - (ov[i] if i < len(ov) else 0)
    return out


def track_at(tracks, t, crossfade=0):
    """Index of the track playing at offset t (seconds); None outside the playlist."""
    starts = start_times(tracks, crossfade)
    if t < 0:
        return None
    for i in range(len(tracks) - 1, -1, -1):
        if starts[i] <= t < starts[i] + tracks[i].seconds:
            return i
    return None


def artist_seconds(tracks):
    """Seconds of music per artist, keys in order of first appearance."""
    out = {}
    for t in tracks:
        out[t.artist] = out.get(t.artist, 0) + t.seconds
    return out


def summary(tracks, crossfade=0):
    starts = start_times(tracks, crossfade)
    lines = []
    for i, (s, t) in enumerate(zip(starts, tracks)):
        lines.append("%02d %s %s - %s" % (i + 1, fmt_time(s), t.title, t.artist))
    lines.append("Total %s" % fmt_time(total_duration(tracks, crossfade)))
    return lines
