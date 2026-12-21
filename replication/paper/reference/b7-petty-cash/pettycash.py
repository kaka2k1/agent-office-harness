"""Petty cash (imprest) fund. All amounts are integer cents."""

MAX_VOUCHER = 50000
NO_RECEIPT_LIMIT = 2000


class PettyCash:
    def __init__(self, imprest):
        if not isinstance(imprest, int) or imprest <= 0:
            raise ValueError("imprest must be a positive int")
        self.imprest = imprest
        self._vouchers = {}
        self._order = []
        self._next = 1

    def _open(self):
        return [self._vouchers[n] for n in self._order if self._vouchers[n]["status"] == "open"]

    def cash_on_hand(self):
        return self.imprest - sum(v["amount"] for v in self._open())

    def spend(self, amount, category, note="", receipt=True):
        if not isinstance(amount, int) or amount <= 0:
            raise ValueError("amount must be a positive int")
        if amount > MAX_VOUCHER:
            raise ValueError("over the voucher limit")
        if not receipt and amount > NO_RECEIPT_LIMIT:
            raise ValueError("receipt required")
        if amount > self.cash_on_hand():
            raise ValueError("insufficient cash")
        number = "PC-%04d" % self._next
        self._next += 1
        self._vouchers[number] = {"number": number, "amount": amount, "category": category,
                                  "note": note, "receipt": receipt, "status": "open"}
        self._order.append(number)
        return number

    def void(self, number):
        v = self._vouchers[number]
        if v["status"] != "open":
            raise ValueError("voucher is %s" % v["status"])
        v["status"] = "void"

    def needs_replenish(self):
        return self.cash_on_hand() * 5 <= self.imprest

    def replenish(self):
        out = self._open()
        by_cat = {}
        for v in out:
            by_cat[v["category"]] = by_cat.get(v["category"], 0) + v["amount"]
            v["status"] = "reimbursed"
        return {"amount": sum(by_cat.values()), "by_category": by_cat,
                "vouchers": [v["number"] for v in out]}

    def voucher(self, number):
        return dict(self._vouchers[number])

    def statement(self):
        return [dict(self._vouchers[n]) for n in self._order]
