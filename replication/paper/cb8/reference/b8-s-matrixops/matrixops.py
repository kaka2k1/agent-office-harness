"""Matrix layout helpers: spiral order, spiral fill, rotation, anti-diagonals."""


def _check(m):
    if not isinstance(m, (list, tuple)):
        raise ValueError("matrix must be a list of rows")
    if not m:
        return 0, 0
    for row in m:
        if not isinstance(row, (list, tuple)):
            raise ValueError("row must be a list")
    w = len(m[0])
    if any(len(r) != w for r in m):
        raise ValueError("ragged matrix")
    return len(m), w


def _spiral_coords(rows, cols, clockwise=True):
    """Coordinates of a rows x cols grid in spiral order starting at top-left."""
    out = []
    top, bottom, left, right = 0, rows - 1, 0, cols - 1
    if clockwise:
        while top <= bottom and left <= right:
            for j in range(left, right + 1):
                out.append((top, j))
            for i in range(top + 1, bottom + 1):
                out.append((i, right))
            if top < bottom:
                for j in range(right - 1, left - 1, -1):
                    out.append((bottom, j))
            if left < right:
                for i in range(bottom - 1, top, -1):
                    out.append((i, left))
            top += 1
            bottom -= 1
            left += 1
            right -= 1
    else:
        while top <= bottom and left <= right:
            for i in range(top, bottom + 1):
                out.append((i, left))
            for j in range(left + 1, right + 1):
                out.append((bottom, j))
            if left < right:
                for i in range(bottom - 1, top - 1, -1):
                    out.append((i, right))
            if top < bottom:
                for j in range(right - 1, left, -1):
                    out.append((top, j))
            top += 1
            bottom -= 1
            left += 1
            right -= 1
    return out


def spiral_order(m, clockwise=True):
    rows, cols = _check(m)
    return [m[i][j] for i, j in _spiral_coords(rows, cols, clockwise)]


def spiral_matrix(rows, cols, clockwise=True):
    for x in (rows, cols):
        if isinstance(x, bool) or not isinstance(x, int) or x < 0:
            raise ValueError("rows and cols must be ints >= 0")
    if rows == 0 or cols == 0:
        return []
    grid = [[0] * cols for _ in range(rows)]
    for n, (i, j) in enumerate(_spiral_coords(rows, cols, clockwise), 1):
        grid[i][j] = n
    return grid


def _rot_cw(m):
    return [list(r) for r in zip(*m[::-1])]


def rotate(m, k=1):
    rows, cols = _check(m)
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an int")
    if rows == 0 or cols == 0:
        return []
    out = [list(r) for r in m]
    for _ in range(k % 4):
        out = _rot_cw(out)
    return out


def rotate_in_place(m, k=1):
    rows, cols = _check(m)
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an int")
    if rows != cols:
        raise ValueError("square matrix required")
    if not isinstance(m, list) or any(not isinstance(r, list) for r in m):
        raise ValueError("lists required")
    n = rows
    for _ in range(k % 4):
        for i in range(n // 2):
            for j in range(i, n - 1 - i):
                t = m[i][j]
                m[i][j] = m[n - 1 - j][i]
                m[n - 1 - j][i] = m[n - 1 - i][n - 1 - j]
                m[n - 1 - i][n - 1 - j] = m[j][n - 1 - i]
                m[j][n - 1 - i] = t
    return None


def diagonals(m):
    rows, cols = _check(m)
    if rows == 0 or cols == 0:
        return []
    out = []
    for s in range(rows + cols - 1):
        out.append([m[i][s - i] for i in range(max(0, s - cols + 1), min(rows - 1, s) + 1)])
    return out
