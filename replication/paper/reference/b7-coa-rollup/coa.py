"""Hierarchical chart of accounts with roll-up balances (integer cents, debit > 0)."""

KINDS = ("asset", "liability", "equity", "revenue", "expense")


def parse_code(code):
    if not isinstance(code, str) or not code:
        raise ValueError("bad account code")
    parts = code.split(".")
    out = []
    for p in parts:
        if not p or len(p) > 4 or not (p.isascii() and p.isdigit()):
            raise ValueError("bad account code: %r" % code)
        if len(p) > 1 and p[0] == "0":
            raise ValueError("leading zero in %r" % code)
        out.append(int(p))
    return tuple(out)


def _parent(code):
    return code.rsplit(".", 1)[0] if "." in code else None


class Chart:
    def __init__(self):
        self._acc = {}

    def _get(self, code):
        if code not in self._acc:
            raise KeyError(code)
        return self._acc[code]

    def add(self, code, name, kind):
        parse_code(code)
        if code in self._acc:
            raise ValueError("duplicate account " + code)
        if kind not in KINDS:
            raise ValueError("bad kind")
        par = _parent(code)
        if par is not None:
            if par not in self._acc:
                raise ValueError("missing parent " + par)
            p = self._acc[par]
            if p["kind"] != kind:
                raise ValueError("kind differs from parent")
            if p["own"] != 0 or p["posted"]:
                raise ValueError("parent has direct postings")
        self._acc[code] = {"name": name, "kind": kind, "own": 0, "posted": False}

    def post(self, code, amount):
        if not isinstance(amount, int):
            raise ValueError("amount must be int")
        acc = self._get(code)
        if self.children(code):
            raise ValueError("not a leaf account")
        acc["own"] += amount
        acc["posted"] = True

    def children(self, code):
        self._get(code)
        kids = [c for c in self._acc if _parent(c) == code]
        return sorted(kids, key=parse_code)

    def ancestors(self, code):
        self._get(code)
        out = []
        par = _parent(code)
        while par is not None:
            out.append(par)
            par = _parent(par)
        return out[::-1]

    def balance(self, code):
        acc = self._get(code)
        return acc["own"] + sum(self.balance(c) for c in self.children(code))

    def trial_balance(self):
        return [(c, self._acc[c]["name"], self.balance(c)) for c in sorted(self._acc, key=parse_code)]

    def _roots(self):
        return [c for c in self._acc if _parent(c) is None]

    def totals_by_kind(self):
        out = {}
        for c in self._roots():
            k = self._acc[c]["kind"]
            out[k] = out.get(k, 0) + self.balance(c)
        return out

    def is_balanced(self):
        return sum(self.balance(c) for c in self._roots()) == 0
