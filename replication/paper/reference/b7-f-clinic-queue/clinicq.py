"""Walk-in ticket queue for a clinic front desk (administration only, no medical data)."""

SERVICES = ("general", "vaccine", "lab")


class ClinicQueue:
    def __init__(self, max_urgent_streak=None):
        if max_urgent_streak is not None and max_urgent_streak < 1:
            raise ValueError("max_urgent_streak must be >= 1")
        self._limit = max_urgent_streak
        self._streak = 0        # consecutive urgent tickets called since the last normal one
        self._tickets = []      # waiting tickets in arrival order
        self._next_no = 1

    def take_ticket(self, name, urgent=False, service="general"):
        """Register a walk-in and return the ticket number (1, 2, 3, ...)."""
        if not isinstance(name, str) or not name.strip():
            raise ValueError("name required")
        if service not in SERVICES:
            raise ValueError("unknown service: %r" % (service,))
        ticket = {"no": self._next_no, "name": name.strip(), "urgent": bool(urgent), "service": service}
        self._next_no += 1
        self._tickets.append(ticket)
        return ticket["no"]

    def _pool(self, service):
        if service is not None and service not in SERVICES:
            raise ValueError("unknown service: %r" % (service,))
        return [t for t in self._tickets if service is None or t["service"] == service]

    def _pick(self, pool, streak):
        urgent = [t for t in pool if t["urgent"]]
        normal = [t for t in pool if not t["urgent"]]
        if self._limit is not None and streak >= self._limit and normal:
            return normal[0]
        if urgent:
            return urgent[0]
        return normal[0] if normal else None

    def call_next(self, service=None):
        """Remove and return the ticket (a dict copy) to be served next, or None."""
        ticket = self._pick(self._pool(service), self._streak)
        if ticket is None:
            return None
        self._tickets.remove(ticket)
        self._streak = self._streak + 1 if ticket["urgent"] else 0
        return dict(ticket)

    def waiting(self, service=None):
        """Ticket numbers in the order they will be called."""
        pool, streak, out = self._pool(service), self._streak, []
        while pool:
            ticket = self._pick(pool, streak)
            pool.remove(ticket)
            out.append(ticket["no"])
            streak = streak + 1 if ticket["urgent"] else 0
        return out

    def position(self, ticket, service=None):
        """1-based place in the call order, or None if the ticket is not waiting."""
        order = self.waiting(service)
        return order.index(ticket) + 1 if ticket in order else None

    def cancel(self, ticket):
        for t in self._tickets:
            if t["no"] == ticket:
                self._tickets.remove(t)
                return True
        return False

    def __len__(self):
        return len(self._tickets)
