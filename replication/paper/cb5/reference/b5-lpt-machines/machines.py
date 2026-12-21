"""Longest-processing-time (LPT) job assignment to identical machines."""
import math


def _check(jobs, n_machines):
    if n_machines < 1:
        raise ValueError("need at least one machine")
    seen = set()
    for name, dur in jobs:
        if dur <= 0:
            raise ValueError("duration must be > 0 for %r" % (name,))
        if name in seen:
            raise ValueError("duplicate job %r" % (name,))
        seen.add(name)


def assign(jobs, n_machines):
    """jobs: [(name, duration)]. Longest job first (ties: name ascending); each job goes to the
    machine with the smallest current load (ties: lowest machine index).
    Returns one list of job names per machine, in the order they were assigned."""
    _check(jobs, n_machines)
    order = sorted(jobs, key=lambda j: (-j[1], j[0]))
    loads = [0] * n_machines
    plan = [[] for _ in range(n_machines)]
    for name, dur in order:
        m = min(range(n_machines), key=lambda i: (loads[i], i))
        plan[m].append(name)
        loads[m] += dur
    return plan


def loads(jobs, assignment):
    dur = dict(jobs)
    return [sum(dur[n] for n in machine) for machine in assignment]


def makespan(jobs, n_machines):
    if not jobs:
        _check(jobs, n_machines)
        return 0
    return max(loads(jobs, assign(jobs, n_machines)))


def imbalance(jobs, n_machines):
    """Largest load minus smallest load over all machines (idle machines count as 0)."""
    ls = loads(jobs, assign(jobs, n_machines))
    return max(ls) - min(ls)


def lower_bound(jobs, n_machines):
    """Best possible makespan: max(ceil(total / n_machines), longest job); 0 for no jobs."""
    _check(jobs, n_machines)
    if not jobs:
        return 0
    total = sum(d for _, d in jobs)
    return max(math.ceil(total / n_machines), max(d for _, d in jobs))


def finish_times(jobs, n_machines):
    """job name -> finish time when each machine runs its jobs back to back in assignment order."""
    out = {}
    dur = dict(jobs)
    for machine in assign(jobs, n_machines):
        t = 0
        for name in machine:
            t += dur[name]
            out[name] = t
    return out
