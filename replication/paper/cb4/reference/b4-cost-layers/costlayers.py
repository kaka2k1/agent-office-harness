"""FIFO cost layers for stock valuation. Quantities and unit costs are ints (cents)."""
import math
from fractions import Fraction


def _half_up(x):
    return int(math.floor(Fraction(x) + Fraction(1, 2)))


class CostLedger:
    def __init__(self):
        self._layers = []          # [qty, unit_cost], oldest first

    @staticmethod
    def _check(qty, unit_cost):
        if qty <= 0 or unit_cost < 0:
            raise ValueError("qty must be > 0 and unit_cost >= 0")

    def _merge(self):
        merged = []
        for qty, cost in self._layers:
            if merged and merged[-1][1] == cost:
                merged[-1][0] += qty
            else:
                merged.append([qty, cost])
        self._layers = merged

    def receive(self, qty, unit_cost):
        """New stock goes to the back; same unit cost as the newest layer merges into it."""
        self._check(qty, unit_cost)
        if self._layers and self._layers[-1][1] == unit_cost:
            self._layers[-1][0] += qty
        else:
            self._layers.append([qty, unit_cost])

    def on_hand(self):
        return sum(q for q, _c in self._layers)

    def value(self):
        return sum(q * c for q, c in self._layers)

    def avg_cost(self):
        """value / on_hand, half up; None when empty."""
        n = self.on_hand()
        if n == 0:
            return None
        return _half_up(Fraction(self.value(), n))

    def layers(self):
        return [(q, c) for q, c in self._layers]

    def issue(self, qty):
        """Take qty from the oldest layers. All or nothing: if there is not enough
        stock raise ValueError and leave the ledger untouched.
        Returns {"cost": total cents, "taken": [(qty, unit_cost), ...]}."""
        if qty <= 0:
            raise ValueError("qty must be > 0")
        if qty > self.on_hand():
            raise ValueError("insufficient stock")
        remaining = qty
        taken = []
        cost = 0
        while remaining:
            layer = self._layers[0]
            n = min(remaining, layer[0])
            taken.append((n, layer[1]))
            cost += n * layer[1]
            layer[0] -= n
            remaining -= n
            if layer[0] == 0:
                self._layers.pop(0)
        return {"cost": cost, "taken": taken}

    def unissue(self, taken):
        """Undo an issue (a sales return): put `taken` back at the FRONT in its
        original order, merging with the front layer when the unit cost matches."""
        for qty, cost in taken:
            self._check(qty, cost)
        for qty, cost in reversed(taken):
            if self._layers and self._layers[0][1] == cost:
                self._layers[0][0] += qty
            else:
                self._layers.insert(0, [qty, cost])

    def write_down(self, max_unit_cost):
        """Cap every layer's unit cost at max_unit_cost; return the total value lost."""
        lost = 0
        for layer in self._layers:
            if layer[1] > max_unit_cost:
                lost += layer[0] * (layer[1] - max_unit_cost)
                layer[1] = max_unit_cost
        self._merge()
        return lost


def run_events(events):
    """events: ("receive", qty, unit_cost) or ("issue", qty).
    Returns {"issues": [FIFO cost of each issue], "closing_qty", "closing_value"}."""
    led = CostLedger()
    issues = []
    for ev in events:
        if ev[0] == "receive":
            led.receive(ev[1], ev[2])
        elif ev[0] == "issue":
            issues.append(led.issue(ev[1])["cost"])
        else:
            raise ValueError("unknown event %r" % (ev[0],))
    return {"issues": issues, "closing_qty": led.on_hand(), "closing_value": led.value()}


def moving_average_costs(events):
    """Cost of each issue under the moving-average method.

    Running qty/value; an issue costs value * n / qty rounded half up, except an
    issue that empties the stock, which costs exactly the remaining value."""
    qty = 0
    value = 0
    out = []
    for ev in events:
        if ev[0] == "receive":
            if ev[1] <= 0 or ev[2] < 0:
                raise ValueError("bad receipt")
            qty += ev[1]
            value += ev[1] * ev[2]
        elif ev[0] == "issue":
            n = ev[1]
            if n <= 0 or n > qty:
                raise ValueError("bad issue")
            cost = value if n == qty else _half_up(Fraction(value * n, qty))
            value -= cost
            qty -= n
            out.append(cost)
        else:
            raise ValueError("unknown event %r" % (ev[0],))
    return out
