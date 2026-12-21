"""Bo dem vong (ring buffer) luu cac mau telemetry gan nhat."""


class RingBuffer:
    """Bo dem co dung luong co dinh; day thi mau cu nhat bi ghi de."""

    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self._buf = [None] * capacity
        self._start = 0
        self._size = 0
        self.dropped = 0

    def __len__(self):
        return self._size

    def append(self, x):
        """Them x; tra ve phan tu bi ghi de (None neu khong co)."""
        evicted = None
        if self._size == self.capacity:
            evicted = self._buf[self._start]
            self._buf[self._start] = x
            self._start = (self._start + 1) % self.capacity
            self.dropped += 1
        else:
            self._buf[(self._start + self._size) % self.capacity] = x
            self._size += 1
        return evicted

    def extend(self, iterable):
        for x in iterable:
            self.append(x)

    def items(self):
        """Cac phan tu tu cu nhat den moi nhat."""
        return [self._buf[(self._start + i) % self.capacity] for i in range(self._size)]

    def last(self, n):
        """n phan tu moi nhat, thu tu tu cu den moi."""
        if n <= 0:
            return []
        return self.items()[-n:]

    def peek_oldest(self):
        if not self._size:
            raise IndexError("empty buffer")
        return self._buf[self._start]

    def pop_oldest(self):
        if not self._size:
            raise IndexError("empty buffer")
        x = self._buf[self._start]
        self._buf[self._start] = None
        self._start = (self._start + 1) % self.capacity
        self._size -= 1
        return x

    def resize(self, new_capacity):
        """Doi dung luong; neu nho hon so phan tu thi giu cac phan tu MOI nhat."""
        if new_capacity < 1:
            raise ValueError("capacity must be >= 1")
        cur = self.items()
        if len(cur) > new_capacity:
            self.dropped += len(cur) - new_capacity
            cur = cur[len(cur) - new_capacity:]
        self.capacity = new_capacity
        self._buf = cur + [None] * (new_capacity - len(cur))
        self._start = 0
        self._size = len(cur)

    def clear(self):
        self._buf = [None] * self.capacity
        self._start = 0
        self._size = 0
