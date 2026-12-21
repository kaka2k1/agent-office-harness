import hashlib
from bisect import bisect_left


def hash_key(s):
    return int(hashlib.md5(s.encode("utf-8")).hexdigest()[:8], 16)


class HashRing:
    def __init__(self, vnodes=100):
        if isinstance(vnodes, bool) or not isinstance(vnodes, int) or vnodes < 1:
            raise ValueError("vnodes must be an int >= 1")
        self.vnodes = vnodes
        self._weights = {}
        self._points = []  # sorted list of (position, node)
        self._positions = []

    def _rebuild(self):
        self._positions = [p for p, _ in self._points]

    def add_node(self, name, weight=1):
        if not isinstance(name, str) or not name:
            raise ValueError("bad node name")
        if isinstance(weight, bool) or not isinstance(weight, int) or weight < 1:
            raise ValueError("bad weight")
        if name in self._weights:
            raise ValueError("duplicate node")
        self._weights[name] = weight
        for j in range(self.vnodes * weight):
            self._points.append((hash_key("%s#%d" % (name, j)), name))
        self._points.sort()
        self._rebuild()

    def remove_node(self, name):
        if name not in self._weights:
            raise KeyError(name)
        del self._weights[name]
        self._points = [pt for pt in self._points if pt[1] != name]
        self._rebuild()

    def nodes(self):
        return sorted(self._weights)

    def __len__(self):
        return len(self._points)

    def get_node(self, key):
        if not self._points:
            raise LookupError("empty ring")
        i = bisect_left(self._positions, hash_key(key))
        if i == len(self._points):
            i = 0
        return self._points[i][1]

    def get_nodes(self, key, n):
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValueError("n must be >= 1")
        if not self._points:
            raise LookupError("empty ring")
        start = bisect_left(self._positions, hash_key(key))
        out = []
        total = len(self._points)
        for k in range(total):
            node = self._points[(start + k) % total][1]
            if node not in out:
                out.append(node)
                if len(out) == n or len(out) == len(self._weights):
                    break
        return out
