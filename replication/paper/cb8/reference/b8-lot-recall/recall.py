"""Truy vet lo hang de thu hoi (recall): lo thanh pham duoc lam tu cac lo nguyen lieu."""
from collections import deque


def build_children(production):
    """production: list {"output": lot, "inputs": [lot, ...]} -> dict lot -> set cac lo duoc lam tu no."""
    outputs = [rec["output"] for rec in production]
    if len(set(outputs)) != len(outputs):
        raise ValueError("a lot is produced by more than one record")
    children = {}
    for rec in production:
        out = rec["output"]
        children.setdefault(out, set())
        for lot in rec["inputs"]:
            children.setdefault(lot, set()).add(out)
    indegree = {n: 0 for n in children}
    for kids in children.values():
        for kid in kids:
            indegree[kid] += 1
    queue = deque(n for n, d in indegree.items() if d == 0)
    seen = 0
    while queue:
        node = queue.popleft()
        seen += 1
        for kid in children[node]:
            indegree[kid] -= 1
            if indegree[kid] == 0:
                queue.append(kid)
    if seen != len(children):
        raise ValueError("production records contain a cycle")
    return children


def generations(production, bad_lots):
    """dict lot -> so doi nho nhat tinh tu mot lo loi (lo loi = 0). Chi di xuoi (nguyen lieu -> thanh pham)."""
    children = build_children(production)
    depth = {}
    queue = deque()
    for lot in sorted(set(bad_lots)):
        depth[lot] = 0
        queue.append(lot)
    while queue:
        lot = queue.popleft()
        for kid in sorted(children.get(lot, ())):
            if kid not in depth:
                depth[kid] = depth[lot] + 1
                queue.append(kid)
    return depth


def affected_lots(production, bad_lots):
    return sorted(generations(production, bad_lots))


def root_lots(production, lot):
    """Cac lo goc (khong do record nao san xuat) la to tien cua lot; neu lot la lo goc thi chinh no."""
    build_children(production)
    parents = {rec["output"]: rec["inputs"] for rec in production}
    roots = set()
    seen = set()
    stack = [lot]
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        if cur in parents:
            stack.extend(parents[cur])
        else:
            roots.add(cur)
    return sorted(roots)


def recall_scope(production, shipments, bad_lots):
    depth = generations(production, bad_lots)
    customers = {}
    counted = 0
    for s in shipments:
        if s["qty"] < 0:
            raise ValueError("negative shipment qty")
        if s["lot"] not in depth or s.get("returned") or s["qty"] == 0:
            continue
        customers[s["customer"]] = customers.get(s["customer"], 0) + s["qty"]
        counted += 1
    return {
        "lots": sorted(depth),
        "customers": dict(sorted(customers.items())),
        "shipments": counted,
        "max_generation": max(depth.values(), default=0),
    }
