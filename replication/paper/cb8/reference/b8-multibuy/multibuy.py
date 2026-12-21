"""Khuyen mai mua nhieu (multi-buy) cho gio hang: "3 chon 1 gia", "mua N tang mon re nhat"."""

DEAL_TYPES = ("n_for", "cheapest_free")


def expand_units(cart):
    """Mo gio hang thanh danh sach tung don vi (sku, gia xu)."""
    units = []
    for line in cart:
        if line["qty"] < 0 or line["unit_cents"] < 0:
            raise ValueError("negative qty or price")
        units.extend([(line["sku"], line["unit_cents"])] * line["qty"])
    return units


def validate_deals(deals):
    claimed = set()
    for deal in deals:
        if deal["type"] not in DEAL_TYPES:
            raise ValueError("unknown deal type")
        if deal["n"] < 2:
            raise ValueError("n must be >= 2")
        if deal["type"] == "n_for" and deal["price"] < 0:
            raise ValueError("negative deal price")
        for sku in deal["skus"]:
            if sku in claimed:
                raise ValueError("sku in more than one deal: " + sku)
            claimed.add(sku)


def _pool(deal, units):
    pool = [u for u in units if u[0] in deal["skus"]]
    pool.sort(key=lambda u: (-u[1], u[0]))
    return pool


def deal_discount(deal, units):
    """Tra ve (so nhom co giam, tong giam xu). Cac don vi sap theo gia GIAM DAN, cat thanh nhom n."""
    pool = _pool(deal, units)
    n = deal["n"]
    groups = 0
    discount = 0
    for g in range(len(pool) // n):
        chunk = pool[g * n:(g + 1) * n]
        if deal["type"] == "n_for":
            d = sum(u[1] for u in chunk) - deal["price"]
        else:
            d = chunk[-1][1]
        if d > 0:
            groups += 1
            discount += d
    return groups, discount


def price_cart(cart, deals):
    validate_deals(deals)
    units = expand_units(cart)
    gross = sum(u[1] for u in units)
    applied = []
    total_discount = 0
    for index, deal in enumerate(deals):
        groups, discount = deal_discount(deal, units)
        if discount > 0:
            applied.append({"deal": index, "groups": groups, "discount": discount})
            total_discount += discount
    return {"gross": gross, "discount": total_discount, "total": gross - total_discount, "applied": applied}
