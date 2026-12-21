"""Xep pallet vao vi tri kho (putaway) theo nhiet do, kich thuoc, hang nguy hiem va tai trong."""

TEMPS = ("ambient", "chilled", "frozen")
HEAVY_KG = 800


def eligible(pallet, loc):
    """Pallet co the dat vao vi tri nay khong."""
    if loc["occupied"]:
        return False
    if loc["zone"] != pallet["temp"]:
        return False
    if pallet["height_cm"] > loc["max_height_cm"] or pallet["weight_kg"] > loc["max_weight_kg"]:
        return False
    if pallet["hazmat"] and not loc["hazmat_ok"]:
        return False
    if pallet["weight_kg"] > HEAVY_KG and loc["level"] != 0:
        return False
    return True


def rank_key(pallet, loc):
    """Khoa uu tien (nho hon = tot hon): tranh vi tri hazmat cho hang thuong, gan cua kho, ten vi tri."""
    penalty = 1 if (loc["hazmat_ok"] and not pallet["hazmat"]) else 0
    return (penalty, loc["distance"], loc["loc"])


def putaway(pallets, locations):
    ids = [p["id"] for p in pallets]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate pallet id")
    names = [l["loc"] for l in locations]
    if len(set(names)) != len(names):
        raise ValueError("duplicate location")
    for p in pallets:
        if p["temp"] not in TEMPS:
            raise ValueError("unknown temperature class for " + p["id"])
    free = {l["loc"]: l for l in locations if not l["occupied"]}
    assignments = {}
    unplaced = []
    for p in sorted(pallets, key=lambda p: (-p["weight_kg"], p["id"])):
        candidates = [l for l in free.values() if eligible(p, l)]
        if not candidates:
            unplaced.append(p["id"])
            continue
        best = min(candidates, key=lambda l: rank_key(p, l))
        assignments[p["id"]] = best["loc"]
        del free[best["loc"]]
    return {"assignments": assignments, "unplaced": unplaced}


def utilization(locations, assignments):
    """Theo tung zone: used = vi tri dang co hang + vi tri vua gan, total, pct (nguyen, lam tron xuong)."""
    by_name = {l["loc"]: l for l in locations}
    extra = set()
    for loc_name in assignments.values():
        if loc_name not in by_name or by_name[loc_name]["occupied"] or loc_name in extra:
            raise ValueError("bad assignment " + str(loc_name))
        extra.add(loc_name)
    out = {}
    for l in locations:
        z = out.setdefault(l["zone"], {"used": 0, "total": 0, "pct": 0})
        z["total"] += 1
        if l["occupied"] or l["loc"] in extra:
            z["used"] += 1
    for z in out.values():
        z["pct"] = z["used"] * 100 // z["total"]
    return out
