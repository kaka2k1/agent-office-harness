class UnionFind:
    def __init__(self):
        self._parent = {}
        self._size = {}

    def find(self, x):
        if x not in self._parent:
            self._parent[x] = x
            self._size[x] = 1
            return x
        root = x
        while self._parent[root] != root:
            root = self._parent[root]
        while self._parent[x] != root:
            self._parent[x], x = root, self._parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self._size[ra] < self._size[rb]:
            ra, rb = rb, ra
        self._parent[rb] = ra
        self._size[ra] += self._size[rb]
        return True

    def connected(self, a, b):
        return self.find(a) == self.find(b)

    def size(self, x):
        return self._size[self.find(x)]

    def count(self):
        return sum(1 for x in self._parent if self._parent[x] == x)


def group_accounts(records):
    uf = UnionFind()
    cleaned = []
    for name, emails in records:
        es = []
        for e in emails:
            e = e.strip().lower()
            if e:
                es.append(e)
        cleaned.append((name, es))
        for i, e in enumerate(es):
            uf.find(e)
            if i:
                uf.union(es[0], e)
    groups = {}
    order = []
    noemail = []
    for name, es in cleaned:
        if not es:
            noemail.append({"name": name, "emails": []})
            continue
        root = uf.find(es[0])
        if root not in groups:
            groups[root] = {"name": name, "emails": set()}
            order.append(root)
        groups[root]["emails"].update(es)
    out = [{"name": g["name"], "emails": sorted(g["emails"])} for g in groups.values()]
    out.sort(key=lambda g: g["emails"][0])
    return out + noemail
