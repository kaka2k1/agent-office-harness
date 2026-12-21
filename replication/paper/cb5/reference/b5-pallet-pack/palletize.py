"""Xep hang len pallet theo first-fit decreasing (kho van)."""


def _validate(items, max_weight, max_volume):
    seen = set()
    for it in items:
        if it["id"] in seen:
            raise ValueError("duplicate id: %s" % it["id"])
        seen.add(it["id"])
        if it["weight"] <= 0 or it["volume"] < 0:
            raise ValueError("bad weight/volume for %s" % it["id"])
        if it["weight"] > max_weight or it["volume"] > max_volume:
            raise ValueError("item %s does not fit on an empty pallet" % it["id"])


def pack(items, max_weight, max_volume, max_items=None):
    """items: list dict {id, weight (gam), volume (lit)} -> list pallet {items, weight, volume}."""
    if max_weight <= 0 or max_volume <= 0:
        raise ValueError("limits must be positive")
    if max_items is not None and max_items < 1:
        raise ValueError("max_items must be >= 1")
    _validate(items, max_weight, max_volume)
    order = sorted(items, key=lambda it: (-it["weight"], it["id"]))
    pallets = []
    for it in order:
        for p in pallets:
            fits = (p["weight"] + it["weight"] <= max_weight
                    and p["volume"] + it["volume"] <= max_volume
                    and (max_items is None or len(p["items"]) < max_items))
            if fits:
                target = p
                break
        else:
            target = {"items": [], "weight": 0, "volume": 0}
            pallets.append(target)
        target["items"].append(it["id"])
        target["weight"] += it["weight"]
        target["volume"] += it["volume"]
    return pallets


def utilisation_pct(pallet, max_weight, max_volume):
    """Ti le lap day nguyen (lam tron xuong) = max(%khoi luong, %the tich)."""
    return max(pallet["weight"] * 100 // max_weight, pallet["volume"] * 100 // max_volume)


def heaviest_pallet(pallets):
    """Chi so pallet nang nhat (hoa -> chi so nho nhat); danh sach rong -> None."""
    if not pallets:
        return None
    best = 0
    for i, p in enumerate(pallets):
        if p["weight"] > pallets[best]["weight"]:
            best = i
    return best
