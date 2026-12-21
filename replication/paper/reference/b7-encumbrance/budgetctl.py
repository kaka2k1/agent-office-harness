"""Cost-centre budget control with commitments (encumbrances). Integer cents."""


def approver_for(amount, limits=((100000, "manager"), (1000000, "director"))):
    if not isinstance(amount, int) or amount <= 0:
        raise ValueError("amount must be a positive int")
    for limit, who in limits:
        if amount <= limit:
            return who
    return "cfo"


class Budget:
    def __init__(self, allocations):
        self._alloc = {}
        self._committed = {}
        self._spent = {}
        for cc, amt in allocations.items():
            if not isinstance(amt, int) or amt < 0:
                raise ValueError("bad allocation for %s" % cc)
            self._alloc[cc] = amt
            self._committed[cc] = 0
            self._spent[cc] = 0
        self._commits = {}   # ref -> {"cc", "amount", "open"}
        self._order = []

    def _check(self, cc):
        if cc not in self._alloc:
            raise KeyError(cc)

    def available(self, cc):
        self._check(cc)
        return self._alloc[cc] - self._committed[cc] - self._spent[cc]

    def commit(self, cc, amount, ref):
        self._check(cc)
        if not isinstance(amount, int) or amount <= 0:
            raise ValueError("amount must be a positive int")
        if ref in self._commits:
            raise ValueError("ref already used: %s" % ref)
        if amount > self.available(cc):
            raise ValueError("over budget")
        self._commits[ref] = {"cc": cc, "amount": amount, "open": True}
        self._order.append(ref)
        self._committed[cc] += amount

    def _open_commit(self, ref):
        c = self._commits[ref]
        if not c["open"]:
            raise ValueError("commitment already closed: %s" % ref)
        return c

    def invoice(self, ref, amount):
        c = self._open_commit(ref)
        if not isinstance(amount, int) or amount <= 0:
            raise ValueError("amount must be a positive int")
        if amount * 100 > c["amount"] * 105:
            raise ValueError("invoice exceeds tolerance")
        c["open"] = False
        self._committed[c["cc"]] -= c["amount"]
        self._spent[c["cc"]] += amount

    def cancel(self, ref):
        c = self._open_commit(ref)
        c["open"] = False
        self._committed[c["cc"]] -= c["amount"]

    def summary(self, cc):
        self._check(cc)
        return {"allocation": self._alloc[cc], "committed": self._committed[cc],
                "spent": self._spent[cc], "available": self.available(cc)}

    def transfer(self, src, dst, amount):
        self._check(src)
        self._check(dst)
        if not isinstance(amount, int) or amount <= 0 or src == dst:
            raise ValueError("bad transfer")
        if amount > self.available(src):
            raise ValueError("insufficient available budget")
        self._alloc[src] -= amount
        self._alloc[dst] += amount

    def open_commitments(self, cc):
        self._check(cc)
        return [(r, self._commits[r]["amount"]) for r in self._order
                if self._commits[r]["open"] and self._commits[r]["cc"] == cc]
