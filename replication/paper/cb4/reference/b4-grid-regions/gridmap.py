"""Warehouse floor-plan analysis on character grids ('#' = wall)."""
from collections import deque

ORTHO = [(-1, 0), (1, 0), (0, -1), (0, 1)]
DIAG = [(-1, -1), (-1, 1), (1, -1), (1, 1)]


def parse_grid(text):
    rows = [ln.rstrip() for ln in text.splitlines()]
    while rows and not rows[0]:
        rows.pop(0)
    while rows and not rows[-1]:
        rows.pop()
    if rows and len({len(r) for r in rows}) > 1:
        raise ValueError("rows differ in length")
    return rows


def _inside(grid, r, c):
    return 0 <= r < len(grid) and 0 <= c < len(grid[0])


def neighbors(grid, cell, diagonal=False):
    r, c = cell
    deltas = ORTHO + DIAG if diagonal else ORTHO
    out = []
    for dr, dc in deltas:
        nr, nc = r + dr, c + dc
        if _inside(grid, nr, nc) and grid[nr][nc] != "#":
            out.append((nr, nc))
    return out


def reachable(grid, start, diagonal=False):
    if not _inside(grid, *start):
        raise ValueError("start outside grid")
    if grid[start[0]][start[1]] == "#":
        return set()
    seen = {start}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for nb in neighbors(grid, cur, diagonal):
            if nb not in seen:
                seen.add(nb)
                queue.append(nb)
    return seen


def _regions(grid, diagonal):
    seen = set()
    regions = []
    for r in range(len(grid)):
        for c in range(len(grid[0])):
            if grid[r][c] != "#" and (r, c) not in seen:
                comp = reachable(grid, (r, c), diagonal)
                seen |= comp
                regions.append(comp)
    return regions


def count_regions(grid, diagonal=False):
    return len(_regions(grid, diagonal))


def largest_region(grid, diagonal=False):
    return max((len(r) for r in _regions(grid, diagonal)), default=0)


def shortest_path_len(grid, start, goal, diagonal=False):
    if not _inside(grid, *start) or not _inside(grid, *goal):
        raise ValueError("cell outside grid")
    if grid[start[0]][start[1]] == "#" or grid[goal[0]][goal[1]] == "#":
        return None
    dist = {start: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        if cur == goal:
            return dist[cur]
        for nb in neighbors(grid, cur, diagonal):
            if nb not in dist:
                dist[nb] = dist[cur] + 1
                queue.append(nb)
    return None


def enclosed_cells(grid, diagonal=False):
    if not grid:
        return 0
    h, w = len(grid), len(grid[0])
    total = 0
    for comp in _regions(grid, diagonal):
        touches = any(r in (0, h - 1) or c in (0, w - 1) for r, c in comp)
        if not touches:
            total += len(comp)
    return total
