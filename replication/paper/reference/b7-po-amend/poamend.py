"""Purchase order amendments with partial receipts."""


def _check_lines(lines):
    if not lines:
        raise ValueError("a PO needs at least one line")
    for sku, qty, price in lines:
        if not isinstance(qty, int) or qty <= 0 or not isinstance(price, int) or price < 0:
            raise ValueError("bad line")


class PurchaseOrder:
    def __init__(self, lines):
        lines = list(lines)
        _check_lines(lines)
        self._lines = {}
        self._max_no = 0
        for sku, qty, price in lines:
            self._max_no += 1
            self._lines[self._max_no] = {"sku": sku, "qty": qty, "price": price, "received": 0}
        self.status = "draft"
        self.rev = 0
        self._approved_total = None
        self._history = []

    def total(self):
        return sum(v["qty"] * v["price"] for v in self._lines.values())

    def _update_status(self):
        if all(v["received"] == v["qty"] for v in self._lines.values()):
            self.status = "closed"
        elif any(v["received"] > 0 for v in self._lines.values()):
            self.status = "partial"
        else:
            self.status = "approved"

    def approve(self):
        if self.status not in ("draft", "reapproval"):
            raise ValueError("cannot approve in status %s" % self.status)
        self._approved_total = self.total()
        if not self._history:
            self._history.append({"rev": 0, "total": self._approved_total})
        self._update_status()

    def receive(self, line_no, qty):
        if self.status not in ("approved", "partial"):
            raise ValueError("cannot receive in status %s" % self.status)
        if line_no not in self._lines:
            raise KeyError(line_no)
        ln = self._lines[line_no]
        if not isinstance(qty, int) or qty <= 0 or ln["received"] + qty > ln["qty"]:
            raise ValueError("bad receipt quantity")
        ln["received"] += qty
        self._update_status()

    def amend(self, changes):
        if self.status not in ("approved", "partial"):
            raise ValueError("cannot amend in status %s" % self.status)
        if not changes:
            raise ValueError("no changes")
        work = {k: dict(v) for k, v in self._lines.items()}
        max_no = self._max_no
        for ch in changes:
            op = ch[0]
            if op == "qty":
                ln = work[ch[1]]
                if not isinstance(ch[2], int) or ch[2] <= 0 or ch[2] < ln["received"]:
                    raise ValueError("bad qty")
                ln["qty"] = ch[2]
            elif op == "price":
                ln = work[ch[1]]
                if not isinstance(ch[2], int) or ch[2] < 0 or ln["received"] > 0:
                    raise ValueError("bad price change")
                ln["price"] = ch[2]
            elif op == "add":
                _check_lines([(ch[1], ch[2], ch[3])])
                max_no += 1
                work[max_no] = {"sku": ch[1], "qty": ch[2], "price": ch[3], "received": 0}
            elif op == "remove":
                if work[ch[1]]["received"] > 0 or len(work) == 1:
                    raise ValueError("cannot remove line")
                del work[ch[1]]
            else:
                raise ValueError("unknown operation: %r" % (op,))
        self._lines = work
        self._max_no = max_no
        self.rev += 1
        self._update_status()
        self._history.append({"rev": self.rev, "total": self.total()})
        if self.total() * 100 > self._approved_total * 110:
            self.status = "reapproval"
        return self.rev

    def lines(self):
        return [dict(line_no=n, **self._lines[n]) for n in sorted(self._lines)]

    def open_value(self):
        return sum((v["qty"] - v["received"]) * v["price"] for v in self._lines.values())

    def history(self):
        return [dict(h) for h in self._history]
