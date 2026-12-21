def _prepare(nodes, edges):
    nodeset = set(nodes)
    clean = []
    for u, v, w in edges:
        if u not in nodeset or v not in nodeset:
            raise ValueError("unknown node in edge %r" % ((u, v, w),))
        if u == v:
            continue
        a, b = (u, v) if u <= v else (v, u)
        clean.append((w, a, b, len(clean)))
    clean.sort()
    return sorted(nodeset), clean


def _find(parent, x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def _kruskal(nodeset, clean):
    parent = {n: n for n in nodeset}
    chosen = []
    for e in clean:
        w, a, b, _ = e
        ra, rb = _find(parent, a), _find(parent, b)
        if ra != rb:
            parent[ra] = rb
            chosen.append(e)
    return chosen, len({_find(parent, n) for n in nodeset})


def min_spanning_forest(nodes, edges):
    nodeset, clean = _prepare(nodes, edges)
    chosen, comps = _kruskal(nodeset, clean)
    return {"edges": [(a, b, w) for w, a, b, _ in chosen],
            "total": sum(e[0] for e in chosen),
            "components": comps}


def is_unique_mst(nodes, edges):
    nodeset, clean = _prepare(nodes, edges)
    chosen, _ = _kruskal(nodeset, clean)
    tree = set(chosen)
    adj = {n: [] for n in nodeset}
    for w, a, b, _ in chosen:
        adj[a].append((b, w))
        adj[b].append((a, w))

    def path_max(src, dst):
        stack = [(src, None, None)]
        best = {src: None}
        while stack:
            x, parent, _ = stack.pop()
            if x == dst:
                return best[x]
            for y, w in adj[x]:
                if y != parent and y not in best:
                    cur = best[x]
                    best[y] = w if cur is None else max(cur, w)
                    stack.append((y, x, w))
        return None

    for e in clean:
        if e in tree:
            continue
        w, a, b, _ = e
        m = path_max(a, b)
        if m is not None and m == w:
            return False
    return True
