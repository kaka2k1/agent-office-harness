from collections import deque


def simulate_rr(processes, quantum):
    if not isinstance(quantum, int) or quantum <= 0:
        raise ValueError("quantum must be a positive int")
    seen = set()
    procs = []
    for pid, arrival, burst in processes:
        if pid in seen:
            raise ValueError("duplicate pid %r" % (pid,))
        seen.add(pid)
        if arrival < 0 or burst <= 0:
            raise ValueError("bad arrival/burst for %r" % (pid,))
        procs.append((arrival, len(procs), pid, burst))
    pending = sorted(procs)  # by arrival, then input order
    remaining = {pid: burst for _, _, pid, burst in procs}
    arrival_of = {pid: a for a, _, pid, _ in procs}
    burst_of = dict(remaining)
    queue = deque()
    slices = []
    finish = {}
    t = 0
    pi = 0

    def admit(upto):
        nonlocal pi
        while pi < len(pending) and pending[pi][0] <= upto:
            queue.append(pending[pi][2])
            pi += 1

    admit(t)
    while queue or pi < len(pending):
        if not queue:
            t = pending[pi][0]
            admit(t)
        pid = queue.popleft()
        run = min(quantum, remaining[pid])
        start, end = t, t + run
        if slices and slices[-1][0] == pid and slices[-1][2] == start:
            slices[-1] = (pid, slices[-1][1], end)
        else:
            slices.append((pid, start, end))
        t = end
        remaining[pid] -= run
        admit(t)
        if remaining[pid] > 0:
            queue.append(pid)
        else:
            finish[pid] = t
    turnaround = {pid: finish[pid] - arrival_of[pid] for pid in finish}
    waiting = {pid: turnaround[pid] - burst_of[pid] for pid in finish}
    avg = sum(waiting.values()) / len(waiting) if waiting else 0.0
    return {"slices": slices, "finish": finish, "turnaround": turnaround, "waiting": waiting, "avg_waiting": avg}


def utilisation(result, processes):
    plist = list(processes)
    if not plist or not result["finish"]:
        return 0.0
    span = max(result["finish"].values()) - min(a for _, a, _ in plist)
    return sum(b for _, _, b in plist) / span
