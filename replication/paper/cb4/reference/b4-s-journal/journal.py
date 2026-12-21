"""So nhat ky ke toan kep (so tien la so nguyen xu)."""


class Journal:
    def __init__(self):
        self._entries = {}      # id -> list of (account, debit, credit)
        self._order = []
        self._reversal_of = {}  # id of reversal -> original id
        self._reversed = set()
        self._accounts = set()

    @staticmethod
    def _validate(lines):
        if len(lines) < 2:
            raise ValueError("entry needs at least 2 lines")
        clean = []
        td = tc = 0
        for line in lines:
            account, debit, credit = line
            if not isinstance(account, str) or not account.strip():
                raise ValueError("bad account")
            for v in (debit, credit):
                if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                    raise ValueError("bad amount")
            if (debit > 0) == (credit > 0):
                raise ValueError("exactly one of debit/credit must be > 0")
            clean.append((account.strip(), debit, credit))
            td += debit
            tc += credit
        if td != tc:
            raise ValueError("unbalanced entry")
        return clean

    def post(self, entry_id, lines):
        if entry_id in self._entries:
            raise ValueError("duplicate entry id")
        clean = self._validate(list(lines))
        self._entries[entry_id] = clean
        self._order.append(entry_id)
        for account, _, _ in clean:
            self._accounts.add(account)

    def entries(self):
        return list(self._order)

    def balance(self, account):
        net = 0
        for lines in self._entries.values():
            for acc, d, c in lines:
                if acc == account:
                    net += d - c
        return net

    def trial_balance(self):
        rows = []
        for account in sorted(self._accounts):
            net = self.balance(account)
            if net > 0:
                rows.append((account, net, 0))
            elif net < 0:
                rows.append((account, 0, -net))
            else:
                rows.append((account, 0, 0))
        return rows

    def statement(self, account):
        rows = []
        running = 0
        for eid in self._order:
            for acc, d, c in self._entries[eid]:
                if acc == account:
                    running += d - c
                    rows.append((eid, d, c, running))
        return rows

    def reverse(self, entry_id):
        if entry_id not in self._entries:
            raise KeyError(entry_id)
        if entry_id in self._reversal_of or entry_id in self._reversed:
            raise ValueError("entry cannot be reversed")
        new_id = entry_id + "-R"
        self.post(new_id, [(a, c, d) for a, d, c in self._entries[entry_id]])
        self._reversal_of[new_id] = entry_id
        self._reversed.add(entry_id)
        return new_id
