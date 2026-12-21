"""Enrolment with a waiting list for a class section (education administration)."""


class Section:
    def __init__(self, capacity, strict_fifo=False):
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        self.capacity = capacity
        self.strict_fifo = strict_fifo
        self._enrolled = []     # [student, size] in enrolment order
        self._wait = []         # {"student", "size", "priority", "seq"} entries
        self._seq = 0

    def _known(self, student):
        return any(e[0] == student for e in self._enrolled) or any(w["student"] == student for w in self._wait)

    def _ordered_wait(self):
        return sorted(self._wait, key=lambda w: (-w["priority"], w["seq"]))

    def seats_used(self):
        return sum(size for _, size in self._enrolled)

    def seats_free(self):
        return max(0, self.capacity - self.seats_used())

    def enroll(self, student, size=1, priority=0):
        """'enrolled' when the entry is seated right away, otherwise 'waitlisted'."""
        if not isinstance(size, int) or size < 1 or size > self.capacity:
            raise ValueError("invalid size: %r" % (size,))
        if self._known(student):
            raise ValueError("already registered: %s" % student)
        self._seq += 1
        self._wait.append({"student": student, "size": size, "priority": priority, "seq": self._seq})
        self._promote()
        return "enrolled" if any(e[0] == student for e in self._enrolled) else "waitlisted"

    def _promote(self):
        promoted = []
        while True:
            free = self.seats_free()
            pick = None
            for w in self._ordered_wait():
                if w["size"] <= free:
                    pick = w
                    break
                if self.strict_fifo:
                    break
            if pick is None:
                return promoted
            self._wait.remove(pick)
            self._enrolled.append([pick["student"], pick["size"]])
            promoted.append(pick["student"])

    def drop(self, student):
        """Remove a student. Returns the list of students promoted from the waiting list."""
        for e in self._enrolled:
            if e[0] == student:
                self._enrolled.remove(e)
                return self._promote()
        for w in self._wait:
            if w["student"] == student:
                self._wait.remove(w)
                return self._promote()
        raise ValueError("unknown student: %s" % student)

    def set_capacity(self, capacity):
        """Change the capacity (nobody is evicted); returns the list of students promoted."""
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        self.capacity = capacity
        return self._promote()

    def enrolled(self):
        return [e[0] for e in self._enrolled]

    def waitlist(self):
        return [w["student"] for w in self._ordered_wait()]

    def position(self, student):
        """1-based place on the waiting list, or None."""
        order = self.waitlist()
        return order.index(student) + 1 if student in order else None
