"""Notification throttling: cooldown per user (global) or per (user, channel)."""


class Notifier:
    def __init__(self, cooldown=60, channel_cooldown=None):
        self.cooldown = cooldown
        self.channel_cooldown = channel_cooldown
        self.last_sent = {}   # clock key -> time of last delivered notification
        self.log = []         # delivered: (time, user, channel, message)
        self.suppressed = []  # suppressed: (time, user, channel, message)

    def _key(self, user, channel):
        if self.channel_cooldown is None:
            return user
        if channel is None:
            raise ValueError("channel required in per-channel mode")
        return (user, channel)

    def _cooldown_for(self, channel):
        if self.channel_cooldown is None:
            return self.cooldown
        return self.channel_cooldown.get(channel, self.cooldown)

    def can_send(self, user, now, channel=None):
        key = self._key(user, channel)
        last = self.last_sent.get(key)
        return last is None or now - last >= self._cooldown_for(channel)

    def send(self, user, channel, message, now):
        entry = (now, user, channel, message)
        if self.can_send(user, now, channel):
            self.last_sent[self._key(user, channel)] = now
            self.log.append(entry)
            return True
        self.suppressed.append(entry)
        return False

    def stats(self):
        by_user = {}
        by_channel = {}
        for _, user, channel, _ in self.log:
            by_user[user] = by_user.get(user, 0) + 1
            by_channel.setdefault(channel, {"sent": 0, "suppressed": 0})["sent"] += 1
        for _, _, channel, _ in self.suppressed:
            by_channel.setdefault(channel, {"sent": 0, "suppressed": 0})["suppressed"] += 1
        return {"sent": len(self.log), "suppressed": len(self.suppressed),
                "by_user": by_user, "by_channel": by_channel}


def next_allowed(notifier, user, now, channel=None):
    """Earliest time a notification for `user` (and channel) may be delivered."""
    if notifier.can_send(user, now, channel):
        return now
    return notifier.last_sent[notifier._key(user, channel)] + notifier._cooldown_for(channel)


def digest(notifier):
    """Summary of suppressed notifications, per user or per (user, channel)."""
    per_channel = notifier.channel_cooldown is not None
    groups = {}
    for _, user, channel, message in notifier.suppressed:
        key = (user, channel) if per_channel else user
        g = groups.get(key)
        if g is None:
            g = {"user": user, "count": 0, "last_message": None}
            if per_channel:
                g = {"user": user, "channel": channel, "count": 0, "last_message": None}
            groups[key] = g
        g["count"] += 1
        g["last_message"] = message
    return [groups[k] for k in sorted(groups)]


def replay(events, cooldown=60, channel_cooldown=None):
    """events: list of (now, user, channel, message) in processing order -> stats."""
    n = Notifier(cooldown, channel_cooldown)
    for now, user, channel, message in events:
        n.send(user, channel, message, now)
    return n.stats()
