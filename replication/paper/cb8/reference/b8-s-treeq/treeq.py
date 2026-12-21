"""Rooted tree queries: LCA, distance, path, k-th ancestor, diameter."""
from collections import deque


class Tree:
    def __init__(self, edges, root):
        adj = {root: set()}
        n_edges = 0
        for e in edges:
            a, b = e
            if a == b:
                raise ValueError("self loop")
            adj.setdefault(a, set())
            adj.setdefault(b, set())
            if b in adj[a]:
                raise ValueError("duplicate edge")
            adj[a].add(b)
            adj[b].add(a)
            n_edges += 1
        if n_edges != len(adj) - 1:
            raise ValueError("not a tree")
        self._root = root
        self._parent = {root: None}
        self._depth = {root: 0}
        self._children = {}
        order = [root]
        dq = deque([root])
        while dq:
            u = dq.popleft()
            kids = sorted(adj[u] - {self._parent[u]})
            self._children[u] = kids
            for c in kids:
                self._parent[c] = u
                self._depth[c] = self._depth[u] + 1
                order.append(c)
                dq.append(c)
        if len(order) != len(adj):
            raise ValueError("not connected")
        self._size = {}
        for u in reversed(order):
            self._size[u] = 1 + sum(self._size[c] for c in self._children[u])
        self._adj = adj

    def _need(self, *nodes):
        for n in nodes:
            if n not in self._parent:
                raise KeyError(n)

    @property
    def root(self):
        return self._root

    def nodes(self):
        return sorted(self._parent)

    def parent(self, n):
        self._need(n)
        return self._parent[n]

    def children(self, n):
        self._need(n)
        return list(self._children[n])

    def depth(self, n):
        self._need(n)
        return self._depth[n]

    def subtree_size(self, n):
        self._need(n)
        return self._size[n]

    def kth_ancestor(self, n, k):
        self._need(n)
        if isinstance(k, bool) or not isinstance(k, int) or k < 0:
            raise ValueError("k must be an int >= 0")
        if k > self._depth[n]:
            return None
        while k:
            n = self._parent[n]
            k -= 1
        return n

    def is_ancestor(self, a, b):
        self._need(a, b)
        while b is not None:
            if a == b:
                return True
            b = self._parent[b]
        return False

    def lca(self, a, b):
        self._need(a, b)
        while self._depth[a] > self._depth[b]:
            a = self._parent[a]
        while self._depth[b] > self._depth[a]:
            b = self._parent[b]
        while a != b:
            a, b = self._parent[a], self._parent[b]
        return a

    def distance(self, a, b):
        c = self.lca(a, b)
        return self._depth[a] + self._depth[b] - 2 * self._depth[c]

    def path(self, a, b):
        c = self.lca(a, b)
        up = []
        x = a
        while x != c:
            up.append(x)
            x = self._parent[x]
        down = []
        y = b
        while y != c:
            down.append(y)
            y = self._parent[y]
        return up + [c] + down[::-1]

    def diameter(self):
        def far(src):
            dist = {src: 0}
            dq = deque([src])
            last = src
            while dq:
                u = dq.popleft()
                last = u
                for v in self._adj[u]:
                    if v not in dist:
                        dist[v] = dist[u] + 1
                        dq.append(v)
            return last, dist[last]
        u, _ = far(self._root)
        _, d = far(u)
        return d
