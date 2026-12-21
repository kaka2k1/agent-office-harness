"""Bang xep hang giai dau vong tron.

matches = list (home, away, home_goals, away_goals); mac dinh thang = 3 diem, hoa = 1 diem.
"""


def _validate(match):
    home, away, hg, ag = match
    if home == away:
        raise ValueError("team plays itself: %r" % (home,))
    if hg < 0 or ag < 0:
        raise ValueError("negative goals")


def _blank(team):
    return {"team": team, "played": 0, "won": 0, "drawn": 0, "lost": 0, "gf": 0, "ga": 0, "gd": 0, "pts": 0}


def _tally(matches, win_pts, draw_pts, only=None):
    rows = {}
    for m in matches:
        _validate(m)
        home, away, hg, ag = m
        if only is not None and not (home in only and away in only):
            continue
        for team, gf, ga in ((home, hg, ag), (away, ag, hg)):
            r = rows.setdefault(team, _blank(team))
            r["played"] += 1
            r["gf"] += gf
            r["ga"] += ga
            r["gd"] = r["gf"] - r["ga"]
            if gf > ga:
                r["won"] += 1
                r["pts"] += win_pts
            elif gf == ga:
                r["drawn"] += 1
                r["pts"] += draw_pts
            else:
                r["lost"] += 1
    return rows


def table(matches, win_pts=3, draw_pts=1, h2h=False, deductions=None, teams=None):
    """List dong da xep: pts giam, (h2h neu bat), gd giam, gf giam, ten tang."""
    rows = _tally(matches, win_pts, draw_pts)
    for t in teams or []:
        rows.setdefault(t, _blank(t))
    for t, d in (deductions or {}).items():
        if t in rows:
            rows[t]["pts"] -= d
    mini = {}
    if h2h:
        groups = {}
        for t, r in rows.items():
            groups.setdefault(r["pts"], []).append(t)
        for members in groups.values():
            if len(members) > 1:
                sub = _tally(matches, win_pts, draw_pts, only=set(members))
                for t in members:
                    s = sub.get(t) or _blank(t)
                    mini[t] = (-s["pts"], -s["gd"], -s["gf"])
    def key(r):
        return (-r["pts"],) + mini.get(r["team"], (0, 0, 0)) + (-r["gd"], -r["gf"], r["team"])
    return sorted(rows.values(), key=key)


def positions(matches, win_pts=3, draw_pts=1, h2h=False, deductions=None, teams=None):
    """team -> hang (1-based, lien tiep)."""
    return {r["team"]: i for i, r in enumerate(table(matches, win_pts, draw_pts, h2h, deductions, teams), 1)}


def leader(matches, win_pts=3, draw_pts=1, h2h=False, deductions=None, teams=None):
    t = table(matches, win_pts, draw_pts, h2h, deductions, teams)
    return t[0]["team"] if t else None


def format_table(matches, win_pts=3, draw_pts=1, h2h=False, deductions=None, teams=None):
    return ["%d. %s P%d %dpts GD%+d" % (i, r["team"], r["played"], r["pts"], r["gd"])
            for i, r in enumerate(table(matches, win_pts, draw_pts, h2h, deductions, teams), 1)]


def relegated(matches, n, win_pts=3, draw_pts=1, h2h=False, deductions=None, teams=None):
    """n doi cuoi bang, doi xep cuoi cung dung dau list; n <= 0 -> []."""
    if n <= 0:
        return []
    t = table(matches, win_pts, draw_pts, h2h, deductions, teams)
    return [r["team"] for r in reversed(t)][:n]
