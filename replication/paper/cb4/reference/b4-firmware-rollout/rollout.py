"""Plan staged firmware rollouts for a fleet of devices."""
from itertools import groupby


def parse_version(text):
    if not isinstance(text, str) or not text:
        raise ValueError("empty version")
    parts = text.split(".")
    for p in parts:
        if not p or not (p.isascii() and p.isdigit()):
            raise ValueError("bad version %r" % text)
    return tuple(int(p) for p in parts)


def compare_versions(a, b):
    pa = list(parse_version(a))
    pb = list(parse_version(b))
    size = max(len(pa), len(pb))
    pa += [0] * (size - len(pa))
    pb += [0] * (size - len(pb))
    return (pa > pb) - (pa < pb)


def plan_rollout(devices, target, batch_pct, max_batch=None):
    parse_version(target)
    if isinstance(batch_pct, bool) or not isinstance(batch_pct, int) or not 1 <= batch_pct <= 100:
        raise ValueError("batch_pct must be an int in 1..100")
    if max_batch is not None and (isinstance(max_batch, bool) or not isinstance(max_batch, int) or max_batch < 1):
        raise ValueError("max_batch must be an int >= 1")
    skipped = 0
    deferred = []
    eligible = []
    for dev in devices:
        if compare_versions(dev["version"], target) >= 0:
            skipped += 1
        elif not dev["online"]:
            deferred.append(dev["id"])
        else:
            eligible.append(dev)
    eligible.sort(key=lambda d: (d["ring"], d["id"]))
    size = max(1, -(-len(eligible) * batch_pct // 100))
    if max_batch is not None:
        size = min(size, max_batch)
    batches = []
    for _ring, group in groupby(eligible, key=lambda d: d["ring"]):
        ids = [d["id"] for d in group]
        for i in range(0, len(ids), size):
            batches.append(ids[i:i + size])
    return {"batches": batches, "deferred": sorted(deferred), "skipped": skipped}


def rollout_progress(devices, target):
    updated = pending = offline_pending = 0
    for dev in devices:
        if compare_versions(dev["version"], target) >= 0:
            updated += 1
        elif dev["online"]:
            pending += 1
        else:
            offline_pending += 1
    total = len(devices)
    percent = round(updated / total * 100, 1) if total else 100.0
    return {"updated": updated, "pending": pending, "offline_pending": offline_pending, "percent": percent}
