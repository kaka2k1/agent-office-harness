import pytest

from assign import assign, eligible, loads, summary, unassigned

AGENTS = [
    {"name": "Ann", "skills": ["billing", "tech"], "capacity": 2},
    {"name": "Bob", "skills": ["billing"]},
    {"name": "Cy", "skills": ["tech"], "capacity": 1},
]


def T(tid, skill, priority=0, **kw):
    d = {"id": tid, "skill": skill, "priority": priority}
    d.update(kw)
    return d


def test_eligible():
    assert eligible(AGENTS[0], T("x", "tech")) and not eligible(AGENTS[1], T("x", "tech"))


def test_balanced_by_load_then_name():
    tickets = [T("t1", "billing"), T("t2", "billing"), T("t3", "billing")]
    # t1 -> Ann (tie 0/0 by name), t2 -> Bob (load 0), t3 -> Ann (1/1 tie by name)
    assert assign(tickets, AGENTS) == {"t1": "Ann", "t2": "Bob", "t3": "Ann"}


def test_priority_order_and_capacity():
    tickets = [T("low", "tech"), T("high", "tech", 5), T("mid", "tech", 2), T("extra", "tech", 1)]
    r = assign(tickets, AGENTS)
    assert list(r) == ["low", "high", "mid", "extra"]
    assert r == {"low": None, "high": "Ann", "mid": "Cy", "extra": "Ann"}
    assert unassigned(r) == ["low"]


def test_loads_and_summary():
    tickets = [T("a", "billing"), T("b", "tech"), T("c", "ux")]
    r = assign(tickets, AGENTS)
    assert r == {"a": "Ann", "b": "Cy", "c": None}
    assert loads(r, AGENTS) == {"Ann": 1, "Bob": 0, "Cy": 1}
    s = summary(tickets, AGENTS)
    assert s["assigned"] == 2 and s["unassigned"] == 1 and s["max_load"] == 1
    assert s["by_agent"] == {"Ann": 1, "Bob": 0, "Cy": 1}


def test_duplicate_ids():
    with pytest.raises(ValueError):
        assign([T("a", "tech"), T("a", "tech")], AGENTS)
