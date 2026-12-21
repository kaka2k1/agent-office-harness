class Balancer:
    def __init__(self, weights):
        if not isinstance(weights, dict) or not weights:
            raise ValueError("weights must be a non-empty dict")
        for name, w in weights.items():
            self._check_weight(w)
        self._names = list(weights)
        self._weight = dict(weights)
        self._current = {n: 0 for n in self._names}
        self._up = {n: True for n in self._names}
        self.counts = {n: 0 for n in self._names}

    @staticmethod
    def _check_weight(w):
        if isinstance(w, bool) or not isinstance(w, int) or w < 0:
            raise ValueError("weight must be an int >= 0")

    def _need(self, name):
        if name not in self._weight:
            raise KeyError(name)

    def mark_down(self, name):
        self._need(name)
        self._up[name] = False
        self._current[name] = 0

    def mark_up(self, name):
        self._need(name)
        self._up[name] = True
        self._current[name] = 0

    def set_weight(self, name, weight):
        self._need(name)
        self._check_weight(weight)
        self._weight[name] = weight
        self._current[name] = 0

    def snapshot(self):
        return dict(self._current)

    def next(self):
        active = [n for n in self._names if self._up[n] and self._weight[n] > 0]
        if not active:
            raise RuntimeError("no available node")
        total = 0
        for n in active:
            self._current[n] += self._weight[n]
            total += self._weight[n]
        best = active[0]
        for n in active[1:]:
            if self._current[n] > self._current[best]:
                best = n
        self._current[best] -= total
        self.counts[best] += 1
        return best

    def picks(self, n):
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError("n must be an int >= 0")
        return [self.next() for _ in range(n)]
