"""Loading identical boxes onto pallets. Lengths in cm, weights in grams (all ints).

box    = {"l": int, "w": int, "h": int, "weight": int}
pallet = {"l": int, "w": int, "max_height": int, "max_weight": int, "height": int (optional, default 0)}
"""
import math


def _check(box, pallet):
    for k in ("l", "w", "h", "weight"):
        if box[k] <= 0:
            raise ValueError("box %s must be > 0" % k)
    for k in ("l", "w", "max_height", "max_weight"):
        if pallet[k] <= 0:
            raise ValueError("pallet %s must be > 0" % k)
    if pallet.get("height", 0) < 0:
        raise ValueError("pallet height must be >= 0")


def boxes_per_layer(box, pallet):
    """Best grid of boxes on the pallet footprint, trying both orientations (no mixed orientations)."""
    _check(box, pallet)
    a = (pallet["l"] // box["l"]) * (pallet["w"] // box["w"])
    b = (pallet["l"] // box["w"]) * (pallet["w"] // box["l"])
    return max(a, b)


def layer_count(box, pallet):
    """Whole layers that fit under max_height, which includes the pallet's own base height."""
    _check(box, pallet)
    room = pallet["max_height"] - pallet.get("height", 0)
    return max(0, room // box["h"])


def capacity(box, pallet):
    """Boxes per pallet: min(boxes_per_layer * layer_count, max_weight // box weight)."""
    _check(box, pallet)
    by_space = boxes_per_layer(box, pallet) * layer_count(box, pallet)
    by_weight = pallet["max_weight"] // box["weight"]
    return min(by_space, by_weight)


def pallets_needed(n_boxes, box, pallet):
    """Pallets for n_boxes (0 for no boxes); ValueError if n_boxes < 0 or not even one box fits on a pallet."""
    if n_boxes < 0:
        raise ValueError("negative box count")
    cap = capacity(box, pallet)
    if n_boxes == 0:
        return 0
    if cap == 0:
        raise ValueError("box does not fit on the pallet")
    return math.ceil(n_boxes / cap)


def loading_plan(n_boxes, box, pallet):
    """Boxes per pallet: full pallets first, then the remainder on the last one; [] for no boxes."""
    n = pallets_needed(n_boxes, box, pallet)
    cap = capacity(box, pallet)
    plan = [cap] * n
    if n:
        plan[-1] = n_boxes - cap * (n - 1)
    return plan


def stack_height(count, box, pallet):
    """Height of a pallet carrying `count` boxes: base height + occupied layers * box height (last layer may be partial)."""
    _check(box, pallet)
    if count < 0 or count > capacity(box, pallet):
        raise ValueError("count outside 0..capacity")
    per_layer = boxes_per_layer(box, pallet)
    layers = math.ceil(count / per_layer) if count else 0
    return pallet.get("height", 0) + layers * box["h"]
