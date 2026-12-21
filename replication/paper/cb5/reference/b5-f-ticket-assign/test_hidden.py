import pytest

from assign import assign, loads, summary

AGENTS = [
    {"name": "Ann", "skills": ["billing", "tech"], "capacity": 2},
    {"name": "Bob", "skills": ["billing"]},
    {"name": "Cy", "skills": ["tech"], "capacity": 1},
]
WAGENTS = [
    {"name": "Ann", "skills": ["billing"], "capacity": 5},
    {"name": "Bob", "skills": ["billing"], "capacity": 4},
]


def T(tid, skill="billing", priority=0, **kw):
    d = {"id": tid, "skill": skill, "priority": priority}
    d.update(kw)
    return d


WT = [T("h", priority=3, weight=4), T("m", priority=2, weight=3), T("l", priority=1, weight=1),
      T("x", priority=0, weight=5), T("y", priority=-1, weight=1)]


def test_defaults_unchanged():
    tickets = [T("t1"), T("t2"), T("t3")]
    assert assign(tickets, AGENTS) == {"t1": "Ann", "t2": "Bob", "t3": "Ann"}
    assert assign(tickets, AGENTS, None, False) == {"t1": "Ann", "t2": "Bob", "t3": "Ann"}
    s = summary(tickets, AGENTS)
    assert s["by_agent"] == {"Ann": 2, "Bob": 1, "Cy": 0} and s["max_load"] == 2 and s["sticky"] == 0


def test_history_overrides_load_balancing():
    tickets = [T("t1", customer="k1")]
    assert assign(tickets, AGENTS) == {"t1": "Ann"}
    assert assign(tickets, AGENTS, {"k1": "Bob"}) == {"t1": "Bob"}
    assert assign(tickets, AGENTS, history={"other": "Bob"}) == {"t1": "Ann"}


def test_history_streak_until_agent_is_full():
    tickets = [T("s%d" % i, priority=3, customer="k") for i in range(1, 5)]
    r = assign(tickets, [AGENTS[0], AGENTS[1]], {"k": "Bob"})
    assert r == {"s1": "Bob", "s2": "Bob", "s3": "Bob", "s4": "Ann"}      # Bob capacity 3, s4 falls back


def test_history_ignored_when_agent_cannot_take_ticket():
    assert assign([T("a", customer="k")], AGENTS, {"k": "Cy"}) == {"a": "Ann"}       # Cy has no billing skill
    assert assign([T("a", customer="k")], AGENTS, {"k": "Zed"}) == {"a": "Ann"}      # unknown agent
    r = assign([T("p9", "tech", 9, customer="k3"), T("p1", "tech", 1, customer="k4")], AGENTS, {"k3": "Cy", "k4": "Cy"})
    assert r == {"p9": "Cy", "p1": "Ann"}                                            # Cy (capacity 1) is full


def test_history_respects_priority_order():
    tickets = [T("low", "tech", 0, customer="k"), T("high", "tech", 7, customer="j")]
    r = assign(tickets, AGENTS, {"k": "Cy", "j": "Cy"})
    assert r == {"low": "Ann", "high": "Cy"}          # the high-priority ticket takes Cy's only slot first


def test_weighted_capacity_and_balancing():
    r = assign(WT, WAGENTS, weighted=True)
    assert r == {"h": "Ann", "m": "Bob", "l": "Bob", "x": None, "y": "Ann"}


def test_heavy_ticket_does_not_block_lighter_later_ones():
    agents = [{"name": "Solo", "skills": ["billing"], "capacity": 3}]
    r = assign([T("big", priority=5, weight=4), T("a", priority=1, weight=2), T("b", priority=0, weight=2)], agents, weighted=True)
    assert r == {"big": None, "a": "Solo", "b": None}
    r = assign([T("a", weight=2), T("b", weight=1), T("c", weight=1)], agents, weighted=True)
    assert r == {"a": "Solo", "b": "Solo", "c": None}       # 2 + 1 == 3 fits exactly, then full


def test_weight_ignored_when_not_weighted_and_defaults_to_one():
    r = assign(WT, WAGENTS)
    assert r == {"h": "Ann", "m": "Bob", "l": "Ann", "x": "Bob", "y": "Ann"}
    r = assign([T("a"), T("b", weight=3)], [{"name": "Z", "skills": ["billing"], "capacity": 4}], weighted=True)
    assert r == {"a": "Z", "b": "Z"}


def test_loads_weighted():
    r = assign(WT, WAGENTS, weighted=True)
    assert loads(r, WAGENTS, WT, True) == {"Ann": 5, "Bob": 4}
    assert loads(r, WAGENTS) == {"Ann": 2, "Bob": 2}
    assert loads(r, WAGENTS, WT) == {"Ann": 2, "Bob": 2}
    with pytest.raises(ValueError):
        loads(r, WAGENTS, None, True)
    with pytest.raises(ValueError):
        loads(r, WAGENTS, weighted=True)


def test_summary_weighted_and_sticky():
    s = summary(WT, WAGENTS, None, True)
    assert s["assigned"] == 4 and s["unassigned"] == 1 and s["max_load"] == 5
    assert s["by_agent"] == {"Ann": 5, "Bob": 4} and s["sticky"] == 0
    tickets = [T("a", customer="k", priority=2), T("b", customer="k", priority=1), T("c", customer="z"),
               T("d", "tech", customer="k")]
    s = summary(tickets, AGENTS, {"k": "Bob"})
    # a, b -> Bob (sticky); d is tech so Bob cannot take it -> Cy; c (no history) -> Ann
    assert s["sticky"] == 2 and s["by_agent"] == {"Ann": 1, "Bob": 2, "Cy": 1}
    assert s["assigned"] == 4 and s["unassigned"] == 0 and s["max_load"] == 2


def test_invalid_weights_and_duplicate_ids():
    for bad in (0, -1):
        with pytest.raises(ValueError):
            assign([T("a", weight=bad)], WAGENTS, weighted=True)
        with pytest.raises(ValueError):
            summary([T("a", weight=bad)], WAGENTS, None, True)
    assert assign([T("a", weight=0)], WAGENTS) == {"a": "Ann"}      # ignored when not weighted
    with pytest.raises(ValueError):
        assign([T("a"), T("a")], WAGENTS, {"k": "Ann"}, True)
