"""Lazy segment tree: range add / range assign, range sum / min / max, first_at_least."""

_NONE = object()


class RangeTree:
    def __init__(self, values):
        vals = list(values)
        for v in vals:
            if isinstance(v, bool) or not isinstance(v, int):
                raise ValueError("values must be ints")
        self._n = len(vals)
        size = max(1, 4 * self._n)
        self._sum = [0] * size
        self._min = [0] * size
        self._max = [0] * size
        self._set = [None] * size     # pending assign
        self._add = [0] * size        # pending add (applied after assign)
        if self._n:
            self._build(1, 0, self._n, vals)

    def __len__(self):
        return self._n

    def _build(self, node, lo, hi, vals):
        if hi - lo == 1:
            self._sum[node] = self._min[node] = self._max[node] = vals[lo]
            return
        mid = (lo + hi) // 2
        self._build(2 * node, lo, mid, vals)
        self._build(2 * node + 1, mid, hi, vals)
        self._pull(node)

    def _pull(self, node):
        l, r = 2 * node, 2 * node + 1
        self._sum[node] = self._sum[l] + self._sum[r]
        self._min[node] = min(self._min[l], self._min[r])
        self._max[node] = max(self._max[l], self._max[r])

    def _apply_set(self, node, length, v):
        self._sum[node] = v * length
        self._min[node] = self._max[node] = v
        self._set[node] = v
        self._add[node] = 0

    def _apply_add(self, node, length, v):
        self._sum[node] += v * length
        self._min[node] += v
        self._max[node] += v
        if self._set[node] is not None:
            self._set[node] += v
        else:
            self._add[node] += v

    def _push(self, node, lo, hi):
        mid = (lo + hi) // 2
        if self._set[node] is not None:
            self._apply_set(2 * node, mid - lo, self._set[node])
            self._apply_set(2 * node + 1, hi - mid, self._set[node])
            self._set[node] = None
        if self._add[node]:
            self._apply_add(2 * node, mid - lo, self._add[node])
            self._apply_add(2 * node + 1, hi - mid, self._add[node])
            self._add[node] = 0

    def _check(self, l, r):
        for x in (l, r):
            if isinstance(x, bool) or not isinstance(x, int):
                raise IndexError("indexes must be ints")
        if not 0 <= l <= r <= self._n:
            raise IndexError("bad range")

    def _update(self, node, lo, hi, l, r, kind, v):
        if r <= lo or hi <= l:
            return
        if l <= lo and hi <= r:
            if kind == "set":
                self._apply_set(node, hi - lo, v)
            else:
                self._apply_add(node, hi - lo, v)
            return
        self._push(node, lo, hi)
        mid = (lo + hi) // 2
        self._update(2 * node, lo, mid, l, r, kind, v)
        self._update(2 * node + 1, mid, hi, l, r, kind, v)
        self._pull(node)

    def add(self, l, r, v):
        self._check(l, r)
        if l < r:
            self._update(1, 0, self._n, l, r, "add", v)

    def assign(self, l, r, v):
        self._check(l, r)
        if l < r:
            self._update(1, 0, self._n, l, r, "set", v)

    def _query(self, node, lo, hi, l, r, arr, comb, neutral):
        if r <= lo or hi <= l:
            return neutral
        if l <= lo and hi <= r:
            return arr[node]
        self._push(node, lo, hi)
        mid = (lo + hi) // 2
        return comb(self._query(2 * node, lo, mid, l, r, arr, comb, neutral),
                    self._query(2 * node + 1, mid, hi, l, r, arr, comb, neutral))

    def sum(self, l, r):
        self._check(l, r)
        if l == r:
            return 0
        return self._query(1, 0, self._n, l, r, self._sum, lambda a, b: a + b, 0)

    def min(self, l, r):
        self._check(l, r)
        if l == r:
            raise ValueError("empty range")
        return self._q2(l, r, self._min, min)

    def max(self, l, r):
        self._check(l, r)
        if l == r:
            raise ValueError("empty range")
        return self._q2(l, r, self._max, max)

    def _q2(self, l, r, arr, f):
        def go(node, lo, hi):
            if r <= lo or hi <= l:
                return None
            if l <= lo and hi <= r:
                return arr[node]
            self._push(node, lo, hi)
            mid = (lo + hi) // 2
            a = go(2 * node, lo, mid)
            b = go(2 * node + 1, mid, hi)
            if a is None:
                return b
            if b is None:
                return a
            return f(a, b)
        return go(1, 0, self._n)

    def get(self, i):
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < self._n:
            raise IndexError(i)
        return self.sum(i, i + 1)

    def first_at_least(self, x, start=0):
        if isinstance(start, bool) or not isinstance(start, int) or not 0 <= start <= self._n:
            raise IndexError(start)
        if start == self._n:
            return -1

        def go(node, lo, hi):
            if hi <= start or self._max[node] < x:
                return -1
            if hi - lo == 1:
                return lo
            self._push(node, lo, hi)
            mid = (lo + hi) // 2
            res = go(2 * node, lo, mid)
            if res != -1:
                return res
            return go(2 * node + 1, mid, hi)
        return go(1, 0, self._n)
