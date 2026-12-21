import heapq


def merge_streams(streams, dedupe=False):
    streams = [list(s) for s in streams]
    for s in streams:
        for a, b in zip(s, s[1:]):
            if b[0] < a[0]:
                raise ValueError("stream not sorted by timestamp")
    heap = []
    for si, s in enumerate(streams):
        if s:
            heap.append((s[0][0], si, 0))
    heapq.heapify(heap)
    out = []
    group_ts = None
    group = []  # payloads already emitted at group_ts
    while heap:
        ts, si, pos = heapq.heappop(heap)
        payload = streams[si][pos][1]
        if pos + 1 < len(streams[si]):
            heapq.heappush(heap, (streams[si][pos + 1][0], si, pos + 1))
        if ts != group_ts:
            group_ts, group = ts, []
        if dedupe and any(payload == g for g in group):
            continue
        group.append(payload)
        out.append((ts, payload, si))
    return out


def merge_window(streams, start, end, dedupe=False):
    return [e for e in merge_streams(streams, dedupe=dedupe) if start <= e[0] < end]


def gaps(merged, max_gap):
    out = []
    for a, b in zip(merged, merged[1:]):
        if b[0] - a[0] > max_gap:
            out.append((a[0], b[0]))
    return out
