"""Single-elimination tournament bracket with seeding and byes."""


def _is_pow2(n):
    return isinstance(n, int) and not isinstance(n, bool) and n >= 1 and n & (n - 1) == 0


def seed_order(size):
    if not _is_pow2(size):
        raise ValueError("size must be a power of two >= 1")
    order = [1]
    n = 1
    while n < size:
        n *= 2
        order = [x for s in order for x in (s, n + 1 - s)]
    return order


def bracket_size(n_teams):
    if isinstance(n_teams, bool) or not isinstance(n_teams, int) or n_teams < 2:
        raise ValueError("need at least 2 teams")
    size = 1
    while size < n_teams:
        size *= 2
    return size


def first_round(teams):
    if len(teams) < 2 or len(set(teams)) != len(teams):
        raise ValueError("need >= 2 distinct teams")
    size = bracket_size(len(teams))
    order = seed_order(size)
    n = len(teams)
    matches = []
    for i in range(0, size, 2):
        s1, s2 = order[i], order[i + 1]
        matches.append((teams[s1 - 1], teams[s2 - 1] if s2 <= n else None))
    return matches


def simulate(teams, winner_fn):
    matches = first_round(teams)
    rounds = []
    while True:
        played = []
        for a, b in matches:
            if b is None:
                played.append((a, None, a))
            else:
                w = winner_fn(a, b)
                if w != a and w != b:
                    raise ValueError("winner must be one of the two teams")
                played.append((a, b, w))
        rounds.append(played)
        if len(played) == 1:
            return {"champion": played[0][2], "rounds": rounds}
        winners = [m[2] for m in played]
        matches = [(winners[i], winners[i + 1]) for i in range(0, len(winners), 2)]
