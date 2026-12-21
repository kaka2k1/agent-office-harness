"""Xep cho ngoi cho su kien."""


class SeatMap:
    def __init__(self, rows, sections):
        sections = list(sections)
        if not isinstance(rows, int) or rows < 1 or not sections or any(
                not isinstance(s, int) or s < 1 for s in sections):
            raise ValueError("invalid layout")
        self.rows = rows
        self.sections = sections
        self.total = sum(sections)
        self._bounds = []
        pos = 1
        for s in sections:
            self._bounds.append((pos, pos + s - 1))
            pos += s
        self._blocked = set()
        self._booked = {}
        self._by_id = {}

    def _check(self, row, seat):
        if not (1 <= row <= self.rows and 1 <= seat <= self.total):
            raise ValueError("seat out of range")

    def is_free(self, row, seat):
        self._check(row, seat)
        return (row, seat) not in self._blocked and (row, seat) not in self._booked

    def block(self, row, seat):
        self._check(row, seat)
        if (row, seat) in self._booked:
            raise ValueError("seat is booked")
        self._blocked.add((row, seat))

    def allocate(self, n, booking_id):
        if not isinstance(n, int) or n < 1:
            raise ValueError("n must be >= 1")
        if booking_id in self._by_id:
            raise ValueError("duplicate booking id")
        center = (self.total + 1) / 2
        for row in range(1, self.rows + 1):
            best = None
            for lo, hi in self._bounds:
                for start in range(lo, hi - n + 2):
                    if all(self.is_free(row, s) for s in range(start, start + n)):
                        key = (abs(start + (n - 1) / 2 - center), start)
                        if best is None or key < best:
                            best = key
            if best is not None:
                start = best[1]
                seats = [(row, s) for s in range(start, start + n)]
                for seat in seats:
                    self._booked[seat] = booking_id
                self._by_id[booking_id] = seats
                return list(seats)
        return None

    def release(self, booking_id):
        if booking_id not in self._by_id:
            raise KeyError(booking_id)
        seats = self._by_id.pop(booking_id)
        for seat in seats:
            del self._booked[seat]
        return len(seats)

    def seats_of(self, booking_id):
        if booking_id not in self._by_id:
            raise KeyError(booking_id)
        return list(self._by_id[booking_id])

    def free_count(self):
        return self.rows * self.total - len(self._blocked) - len(self._booked)

    def render(self):
        lines = []
        for row in range(1, self.rows + 1):
            parts = []
            for lo, hi in self._bounds:
                chars = []
                for s in range(lo, hi + 1):
                    if (row, s) in self._blocked:
                        chars.append("#")
                    elif (row, s) in self._booked:
                        chars.append("o")
                    else:
                        chars.append(".")
                parts.append("".join(chars))
            lines.append(" ".join(parts))
        return lines
