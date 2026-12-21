class SparseMatrix:
    def __init__(self, rows, cols, entries=None):
        if not (isinstance(rows, int) and isinstance(cols, int)) or rows <= 0 or cols <= 0:
            raise ValueError("bad shape")
        self.rows = rows
        self.cols = cols
        self._d = {}
        for (r, c), v in (entries or {}).items():
            self._check(r, c)
            if v != 0:
                self._d[(r, c)] = v

    def _check(self, r, c):
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            raise ValueError("index out of range")

    @property
    def shape(self):
        return (self.rows, self.cols)

    @classmethod
    def from_dense(cls, dense):
        if not dense or not dense[0] or any(len(row) != len(dense[0]) for row in dense):
            raise ValueError("bad dense matrix")
        m = cls(len(dense), len(dense[0]))
        for r, row in enumerate(dense):
            for c, v in enumerate(row):
                if v != 0:
                    m._d[(r, c)] = v
        return m

    def to_dense(self):
        out = [[0] * self.cols for _ in range(self.rows)]
        for (r, c), v in self._d.items():
            out[r][c] = v
        return out

    def get(self, r, c):
        self._check(r, c)
        return self._d.get((r, c), 0)

    def set(self, r, c, v):
        self._check(r, c)
        if v == 0:
            self._d.pop((r, c), None)
        else:
            self._d[(r, c)] = v

    def nnz(self):
        return len(self._d)

    def density(self):
        return len(self._d) / (self.rows * self.cols)

    def items(self):
        return sorted(self._d.items())

    def add(self, other):
        if self.shape != other.shape:
            raise ValueError("shape mismatch")
        out = SparseMatrix(self.rows, self.cols, self._d)
        for k, v in other._d.items():
            out.set(k[0], k[1], out._d.get(k, 0) + v)
        return out

    def scale(self, k):
        return SparseMatrix(self.rows, self.cols, {key: v * k for key, v in self._d.items()})

    def transpose(self):
        return SparseMatrix(self.cols, self.rows, {(c, r): v for (r, c), v in self._d.items()})

    def matmul(self, other):
        if self.cols != other.rows:
            raise ValueError("inner dimension mismatch")
        by_row = {}
        for (r, c), v in other._d.items():
            by_row.setdefault(r, []).append((c, v))
        acc = {}
        for (i, k), a in self._d.items():
            for j, b in by_row.get(k, ()):
                acc[(i, j)] = acc.get((i, j), 0) + a * b
        return SparseMatrix(self.rows, other.cols, acc)

    def __eq__(self, other):
        return isinstance(other, SparseMatrix) and self.shape == other.shape and self._d == other._d

    __hash__ = None
