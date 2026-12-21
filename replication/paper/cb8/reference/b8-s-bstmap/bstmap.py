"""Ordered map as an (unbalanced) binary search tree with order statistics; fully iterative."""


class _Node:
    __slots__ = ("key", "val", "left", "right", "size")

    def __init__(self, key, val):
        self.key = key
        self.val = val
        self.left = None
        self.right = None
        self.size = 1


def _sz(n):
    return n.size if n else 0


class BSTMap:
    def __init__(self, items=None):
        self._root = None
        if items is not None:
            for k, v in items:
                self.insert(k, v)

    def __len__(self):
        return _sz(self._root)

    def _find(self, key):
        n = self._root
        while n is not None:
            if key == n.key:
                return n
            n = n.left if key < n.key else n.right
        return None

    def __contains__(self, key):
        return self._find(key) is not None

    def get(self, key, default=None):
        n = self._find(key)
        return default if n is None else n.val

    def insert(self, key, value):
        if self._root is None:
            self._root = _Node(key, value)
            return
        path = []
        n = self._root
        while n is not None:
            if key == n.key:
                n.val = value
                return
            path.append(n)
            n = n.left if key < n.key else n.right
        new = _Node(key, value)
        parent = path[-1]
        if key < parent.key:
            parent.left = new
        else:
            parent.right = new
        for p in path:
            p.size += 1

    def delete(self, key):
        path = []
        n = self._root
        while n is not None and n.key != key:
            path.append(n)
            n = n.left if key < n.key else n.right
        if n is None:
            return False
        if n.left is not None and n.right is not None:
            path.append(n)
            s = n.right
            while s.left is not None:
                path.append(s)
                s = s.left
            n.key, n.val = s.key, s.val
            target = s
        else:
            target = n
        child = target.left if target.left is not None else target.right
        if not path:
            self._root = child
        else:
            parent = path[-1]
            if parent.left is target:
                parent.left = child
            else:
                parent.right = child
        for p in path:
            p.size -= 1
        return True

    def min_key(self):
        n = self._root
        if n is None:
            raise KeyError("empty")
        while n.left is not None:
            n = n.left
        return n.key

    def max_key(self):
        n = self._root
        if n is None:
            raise KeyError("empty")
        while n.right is not None:
            n = n.right
        return n.key

    def floor(self, key):
        best = None
        n = self._root
        while n is not None:
            if n.key == key:
                return n.key
            if n.key < key:
                best = n.key
                n = n.right
            else:
                n = n.left
        return best

    def ceiling(self, key):
        best = None
        n = self._root
        while n is not None:
            if n.key == key:
                return n.key
            if n.key > key:
                best = n.key
                n = n.left
            else:
                n = n.right
        return best

    def lower(self, key):
        best = None
        n = self._root
        while n is not None:
            if n.key < key:
                best = n.key
                n = n.right
            else:
                n = n.left
        return best

    def higher(self, key):
        best = None
        n = self._root
        while n is not None:
            if n.key > key:
                best = n.key
                n = n.left
            else:
                n = n.right
        return best

    def rank(self, key):
        r = 0
        n = self._root
        while n is not None:
            if key <= n.key:
                n = n.left
            else:
                r += _sz(n.left) + 1
                n = n.right
        return r

    def select(self, k):
        if isinstance(k, bool) or not isinstance(k, int) or not 0 <= k < len(self):
            raise IndexError(k)
        n = self._root
        while True:
            ls = _sz(n.left)
            if k < ls:
                n = n.left
            elif k == ls:
                return n.key
            else:
                k -= ls + 1
                n = n.right

    def items(self):
        out = []
        stack = []
        n = self._root
        while stack or n is not None:
            while n is not None:
                stack.append(n)
                n = n.left
            n = stack.pop()
            out.append((n.key, n.val))
            n = n.right
        return out

    def keys(self):
        return [k for k, _ in self.items()]

    def range_items(self, lo=None, hi=None):
        out = []
        stack = []
        n = self._root
        while stack or n is not None:
            while n is not None:
                if lo is not None and n.key < lo:
                    n = n.right          # left subtree is entirely < lo
                    continue
                stack.append(n)
                n = n.left
            if not stack:
                break
            n = stack.pop()
            if hi is not None and n.key > hi:
                break
            out.append((n.key, n.val))
            n = n.right
        return out

    def height(self):
        if self._root is None:
            return 0
        best = 0
        stack = [(self._root, 1)]
        while stack:
            n, d = stack.pop()
            best = max(best, d)
            if n.left is not None:
                stack.append((n.left, d + 1))
            if n.right is not None:
                stack.append((n.right, d + 1))
        return best
