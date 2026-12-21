"""Heartbeat monitor for IoT devices (caller supplies timestamps)."""
import math


class HeartbeatMonitor:
    def __init__(self, default_interval=30, miss_limit=3):
        if default_interval <= 0:
            raise ValueError("default_interval must be > 0")
        if not isinstance(miss_limit, int) or isinstance(miss_limit, bool) or miss_limit < 1:
            raise ValueError("miss_limit must be an int >= 1")
        self.default_interval = default_interval
        self.miss_limit = miss_limit
        self._devices = {}

    def register(self, device, now, interval=None):
        if interval is None:
            interval = self.default_interval
        if interval <= 0:
            raise ValueError("interval must be > 0")
        rec = self._devices.get(device)
        if rec is None:
            self._devices[device] = {"interval": interval, "last_seen": now, "beats": 0}
        else:
            rec["interval"] = interval

    def beat(self, device, ts):
        if device not in self._devices:
            self.register(device, ts)
        rec = self._devices[device]
        rec["beats"] += 1
        rec["last_seen"] = max(rec["last_seen"], ts)

    def _rec(self, device):
        try:
            return self._devices[device]
        except KeyError:
            raise KeyError(device)

    def last_seen(self, device):
        return self._rec(device)["last_seen"]

    def beats(self, device):
        return self._rec(device)["beats"]

    def missed(self, device, now):
        rec = self._rec(device)
        if now <= rec["last_seen"]:
            return 0
        return int(math.floor((now - rec["last_seen"]) / rec["interval"]))

    def status(self, device, now):
        m = self.missed(device, now)
        if m == 0:
            return "online"
        if m < self.miss_limit:
            return "late"
        return "offline"

    def offline_devices(self, now):
        return sorted(d for d in self._devices if self.status(d, now) == "offline")

    def summary(self, now):
        counts = {"online": 0, "late": 0, "offline": 0}
        for d in self._devices:
            counts[self.status(d, now)] += 1
        return counts

    def deadline(self, device):
        rec = self._rec(device)
        return rec["last_seen"] + rec["interval"] * self.miss_limit
