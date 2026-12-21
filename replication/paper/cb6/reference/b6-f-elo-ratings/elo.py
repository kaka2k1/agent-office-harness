"""Xep hang Elo cho cac tran dau 1-1.

games = list (a, b, result), result = "a" (a thang) | "b" | "draw".
"""
import math


def expected(ra, rb):
    """Xac suat ky vong a thang."""
    return 1.0 / (1.0 + 10 ** ((rb - ra) / 400.0))


def score_of(result):
    if result == "a":
        return 1.0
    if result == "b":
        return 0.0
    if result == "draw":
        return 0.5
    raise ValueError("bad result: %r" % (result,))


def update(ra, rb, score_a, k=32, kb=None, home_adv=0.0, floor=None):
    """Tra ve (ra_moi, rb_moi); score_a trong {0, 0.5, 1}.

    home_adv cong vao ra khi tinh xac suat ky vong (khong doi rating luu). kb = K cua b (None -> bang k).
    floor: sau cap nhat, rating moi cua CA HAI ben khong thap hon floor.
    """
    ea = expected(ra + home_adv, rb)
    kb = k if kb is None else kb
    na = ra + k * (score_a - ea)
    nb = rb + kb * ((1.0 - score_a) - (1.0 - ea))
    if floor is not None:
        na, nb = max(na, floor), max(nb, floor)
    return na, nb


def _play(games, initial, k, provisional_games, provisional_k, home_adv, floor):
    ratings = {}
    played = {}
    steps = []
    for a, b, result in games:
        if a == b:
            raise ValueError("player vs itself: %r" % (a,))
        s = score_of(result)
        ra = ratings.get(a, initial)
        rb = ratings.get(b, initial)
        ka = provisional_k if provisional_k is not None and played.get(a, 0) < provisional_games else k
        kb = provisional_k if provisional_k is not None and played.get(b, 0) < provisional_games else k
        ratings[a], ratings[b] = update(ra, rb, s, ka, kb, home_adv, floor)
        played[a] = played.get(a, 0) + 1
        played[b] = played.get(b, 0) + 1
        steps.append({"a": a, "b": b, "ra": ratings[a], "rb": ratings[b]})
    return ratings, steps


def run(games, initial=1000.0, k=32, provisional_games=0, provisional_k=None, home_adv=0.0, floor=None):
    """player -> rating, khoa sap tang dan."""
    ratings, _ = _play(games, initial, k, provisional_games, provisional_k, home_adv, floor)
    return {p: ratings[p] for p in sorted(ratings)}


def history(games, initial=1000.0, k=32, provisional_games=0, provisional_k=None, home_adv=0.0, floor=None):
    """Moi tran mot dict {"a", "b", "ra", "rb"} = rating MOI cua hai ben sau tran do."""
    _, steps = _play(games, initial, k, provisional_games, provisional_k, home_adv, floor)
    return steps


def _round_half_up(x):
    return int(math.floor(x + 0.5))


def leaderboard(ratings, n=None):
    """List (ten, rating lam tron half up) theo rating giam dan, hoa thi ten tang; n gioi han so dong."""
    rows = sorted(ratings.items(), key=lambda kv: (-kv[1], kv[0]))
    rows = [(p, _round_half_up(r)) for p, r in rows]
    return rows if n is None else rows[:max(n, 0)]
