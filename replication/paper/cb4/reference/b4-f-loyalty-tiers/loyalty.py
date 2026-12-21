"""Loyalty points: customers earn points on purchases and redeem them later.

Money is integer cents. One point is earned per full 100 cents spent, optionally
multiplied by a tier multiplier (percent) depending on lifetime points.
"""


def tier_for(lifetime, tiers):
    """(name, multiplier_pct) of the highest tier whose minimum is <= lifetime."""
    if not tiers:
        return ("base", 100)
    best = tiers[0]
    for t in tiers:
        if t[1] <= lifetime and t[1] >= best[1]:
            best = t
    return (best[0], best[2])


def points_for(amount_cents, multiplier_pct=100):
    """Points earned for one purchase."""
    if amount_cents < 0:
        raise ValueError("amount must be >= 0")
    base = amount_cents // 100
    return base * multiplier_pct // 100


class Account:
    def __init__(self, customer, tiers=None):
        self.customer = customer
        self.tiers = tiers
        self.entries = []  # ("earn" | "redeem", points)

    def lifetime_earned(self):
        return sum(p for kind, p in self.entries if kind == "earn")

    def redeemed(self):
        return sum(p for kind, p in self.entries if kind == "redeem")

    def balance(self):
        return self.lifetime_earned() - self.redeemed()

    def tier(self):
        return tier_for(self.lifetime_earned(), self.tiers)[0]

    def earn(self, amount_cents):
        _, pct = tier_for(self.lifetime_earned(), self.tiers)
        pts = points_for(amount_cents, pct)
        self.entries.append(("earn", pts))
        return pts

    def redeem(self, points):
        if points <= 0:
            raise ValueError("points must be > 0")
        if points > self.balance():
            raise ValueError("insufficient points")
        self.entries.append(("redeem", points))
        return self.balance()


def _to_next(account):
    if not account.tiers:
        return None
    life = account.lifetime_earned()
    higher = [t[1] for t in account.tiers if t[1] > life]
    if not higher:
        return None
    return min(higher) - life


def statement(account):
    return {
        "customer": account.customer,
        "earned": account.lifetime_earned(),
        "redeemed": account.redeemed(),
        "balance": account.balance(),
        "tier": account.tier(),
        "to_next": _to_next(account),
    }


def process(purchases, tiers=None):
    """purchases: list of (customer, amount_cents) in order -> {customer: statement}."""
    accounts = {}
    for customer, amount in purchases:
        acc = accounts.get(customer)
        if acc is None:
            acc = accounts[customer] = Account(customer, tiers)
        acc.earn(amount)
    return {c: statement(a) for c, a in accounts.items()}
