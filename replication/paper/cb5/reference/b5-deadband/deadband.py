"""Bao cao theo ngoai le (report-by-exception) cho cam bien: chi gui khi gia tri doi du lon."""
import bisect


class DeadbandReporter:
    """Quyet dinh mau nao cua cam bien duoc gui di."""

    def __init__(self, deadband, heartbeat_s=None, min_interval_s=0):
        if deadband < 0 or min_interval_s < 0:
            raise ValueError("deadband and min_interval_s must be >= 0")
        if heartbeat_s is not None and heartbeat_s <= 0:
            raise ValueError("heartbeat_s must be > 0")
        self.deadband = deadband
        self.heartbeat_s = heartbeat_s
        self.min_interval_s = min_interval_s
        self.reported = []
        self._last_ts = None

    def offer(self, ts, value):
        """Tra ve True neu mau (ts, value) duoc bao cao."""
        if self._last_ts is not None and ts < self._last_ts:
            raise ValueError("timestamp went backwards")
        self._last_ts = ts
        if not self.reported:
            self.reported.append((ts, value))
            return True
        r_ts, r_val = self.reported[-1]
        age = ts - r_ts
        due = self.heartbeat_s is not None and age >= self.heartbeat_s
        changed = abs(value - r_val) >= self.deadband and age >= self.min_interval_s
        send = due or changed
        if send:
            self.reported.append((ts, value))
        return send


def compress(samples, deadband, heartbeat_s=None, min_interval_s=0):
    """samples: list (ts, value) -> list (ts, value) duoc bao cao."""
    rep = DeadbandReporter(deadband, heartbeat_s, min_interval_s)
    for ts, value in samples:
        rep.offer(ts, value)
    return list(rep.reported)


def reconstruct(reported, ts_list):
    """Gia tri giu bac thang tai moi thoi diem; None neu truoc ban ghi dau tien."""
    keys = [r[0] for r in reported]
    out = []
    for t in ts_list:
        i = bisect.bisect_right(keys, t) - 1
        out.append(reported[i][1] if i >= 0 else None)
    return out


def max_error(samples, reported):
    """Sai lech tuyet doi lon nhat giua mau that va gia tri tai tao (bo qua mau truoc ban ghi dau)."""
    held = reconstruct(reported, [ts for ts, _ in samples])
    errs = [abs(v - h) for (_, v), h in zip(samples, held) if h is not None]
    return max(errs) if errs else 0
