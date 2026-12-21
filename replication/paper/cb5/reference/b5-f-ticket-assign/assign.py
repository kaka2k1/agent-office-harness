"""Assign support tickets to agents by skill, priority and current load."""

DEFAULT_CAPACITY = 3


def eligible(agent, ticket):
    return ticket["skill"] in agent["skills"]


def _validate(tickets):
    seen = set()
    for t in tickets:
        if t["id"] in seen:
            raise ValueError("duplicate ticket id %r" % (t["id"],))
        seen.add(t["id"])


def _weight(ticket, weighted):
    if not weighted:
        return 1
    w = ticket.get("weight", 1)
    if w <= 0:
        raise ValueError("ticket weight must be > 0")
    return w


def assign(tickets, agents, history=None, weighted=False):
    """ticket id -> agent name (or None when nobody can take it), keys in input order.

    Tickets are handled by priority (higher first; missing = 0; ties by input order). A ticket goes to its
    sticky agent (history[customer]) when that agent exists, has the skill and still has room; otherwise to the
    eligible agent with room and the LOWEST load so far (ties by agent name). Load and capacity count tickets,
    or ticket weights when weighted=True."""
    _validate(tickets)
    history = history or {}
    cap = {a["name"]: a.get("capacity", DEFAULT_CAPACITY) for a in agents}
    by_name = {a["name"]: a for a in agents}
    load = {a["name"]: 0 for a in agents}
    result = {}
    order = sorted(range(len(tickets)), key=lambda i: (-tickets[i].get("priority", 0), i))
    for i in order:
        t = tickets[i]
        w = _weight(t, weighted)

        def fits(name):
            return eligible(by_name[name], t) and load[name] + w <= cap[name]

        pref = history.get(t.get("customer"))
        if pref in by_name and fits(pref):
            name = pref
        else:
            cands = [a["name"] for a in agents if fits(a["name"])]
            name = min(cands, key=lambda n: (load[n], n)) if cands else None
        if name is not None:
            load[name] += w
        result[t["id"]] = name
    return {t["id"]: result[t["id"]] for t in tickets}


def loads(assignments, agents, tickets=None, weighted=False):
    """agent name -> load (tickets, or total ticket weight when weighted), in agent order."""
    if weighted and tickets is None:
        raise ValueError("weighted loads need the tickets")
    by_id = {t["id"]: t for t in tickets or ()}
    out = {a["name"]: 0 for a in agents}
    for tid, name in assignments.items():
        if name is not None:
            out[name] += _weight(by_id[tid], True) if weighted else 1
    return out


def unassigned(assignments):
    return [tid for tid, name in assignments.items() if name is None]


def summary(tickets, agents, history=None, weighted=False):
    result = assign(tickets, agents, history, weighted)
    per_agent = loads(result, agents, tickets, weighted)
    history = history or {}
    sticky = sum(1 for t in tickets if t.get("customer") in history and result[t["id"]] == history[t["customer"]])
    return {
        "assigned": len(result) - len(unassigned(result)),
        "unassigned": len(unassigned(result)),
        "max_load": max(per_agent.values()) if per_agent else 0,
        "by_agent": per_agent,
        "sticky": sticky,
    }
