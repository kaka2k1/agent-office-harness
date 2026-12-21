import copy

import pytest

from putaway import HEAVY_KG, eligible, putaway, rank_key, utilization


def P(pid, temp="ambient", h=100, w=100, hz=False):
    return {"id": pid, "temp": temp, "height_cm": h, "weight_kg": w, "hazmat": hz}


def L(name, zone="ambient", maxh=200, maxw=1000, hz=False, level=0, dist=10, occ=False):
    return {"loc": name, "zone": zone, "max_height_cm": maxh, "max_weight_kg": maxw,
            "hazmat_ok": hz, "level": level, "distance": dist, "occupied": occ}


def test_constant():
    assert HEAVY_KG == 800


def test_eligible_basic_limits_inclusive():
    assert eligible(P("p"), L("a"))
    assert not eligible(P("p"), L("a", occ=True))
    assert not eligible(P("p", temp="frozen"), L("a"))
    assert eligible(P("p", h=200), L("a", maxh=200))
    assert not eligible(P("p", h=201), L("a", maxh=200))
    assert eligible(P("p", w=1000), L("a", maxw=1000))
    assert not eligible(P("p", w=1001), L("a", maxw=1000))


def test_eligible_hazmat():
    assert eligible(P("p", hz=True), L("a", hz=True))
    assert not eligible(P("p", hz=True), L("a", hz=False))
    assert eligible(P("p", hz=False), L("a", hz=True))      # allowed (but ranked last)


def test_eligible_heavy_only_on_ground():
    assert eligible(P("p", w=800), L("a", level=2))
    assert not eligible(P("p", w=801), L("a", level=2))
    assert eligible(P("p", w=801), L("a", level=0))
    assert eligible(P("p", w=100), L("a", level=3))


def test_rank_key_penalty_then_distance_then_name():
    p = P("p")
    assert rank_key(p, L("b", dist=5, hz=True)) > rank_key(p, L("z", dist=50))
    assert rank_key(p, L("a", dist=5)) < rank_key(p, L("a", dist=6))
    assert rank_key(p, L("a", dist=5)) < rank_key(p, L("b", dist=5))
    assert rank_key(P("h", hz=True), L("a", dist=5, hz=True))[0] == 0


def test_plain_pallet_avoids_hazmat_location_when_alternative_exists():
    locs = [L("H1", hz=True, dist=1), L("N1", dist=9)]
    r = putaway([P("p1")], locs)
    assert r == {"assignments": {"p1": "N1"}, "unplaced": []}
    r = putaway([P("p1"), P("p2")], locs)
    assert r["assignments"] == {"p1": "N1", "p2": "H1"}     # last resort for p2


def test_hazmat_pallet_needs_hazmat_location():
    locs = [L("N1", dist=1), L("H1", hz=True, dist=9)]
    r = putaway([P("p1", hz=True), P("p2", hz=True)], locs)
    assert r == {"assignments": {"p1": "H1"}, "unplaced": ["p2"]}


def test_heaviest_first_gets_ground_slot():
    locs = [L("G1", dist=10, level=0), L("U1", dist=15, level=1)]
    r = putaway([P("A", w=100), P("B", w=900)], locs)
    assert r == {"assignments": {"B": "G1", "A": "U1"}, "unplaced": []}


def test_heavy_ties_by_id_and_distance_ties_by_name():
    locs = [L("Z", dist=3), L("Y", dist=3), L("X", dist=4)]
    r = putaway([P("b", w=500), P("a", w=500), P("c", w=500)], locs)
    assert r["assignments"] == {"a": "Y", "b": "Z", "c": "X"}


def test_unplaced_in_processing_order_and_temp_zones():
    locs = [L("A1"), L("C1", zone="chilled", dist=2, maxh=50)]
    pallets = [P("p1", w=10), P("p2", w=300), P("p3", temp="chilled", h=60), P("p4", temp="frozen", w=700), P("p5", temp="chilled", h=50)]
    r = putaway(pallets, locs)
    assert r["assignments"] == {"p2": "A1", "p5": "C1"}
    assert r["unplaced"] == ["p4", "p3", "p1"]


def test_occupied_and_inputs_not_mutated():
    locs = [L("A1", occ=True, dist=1), L("A2", dist=5)]
    pallets = [P("p1")]
    snap = (copy.deepcopy(pallets), copy.deepcopy(locs))
    r = putaway(pallets, locs)
    assert r["assignments"] == {"p1": "A2"}
    assert (pallets, locs) == snap
    assert putaway([], locs) == {"assignments": {}, "unplaced": []}


def test_putaway_validation():
    with pytest.raises(ValueError):
        putaway([P("a"), P("a")], [L("x")])
    with pytest.raises(ValueError):
        putaway([P("a")], [L("x"), L("x", dist=2)])
    with pytest.raises(ValueError):
        putaway([P("a", temp="warm")], [L("x")])


def test_utilization():
    locs = [L("a1", occ=True), L("a2"), L("a3"), L("c1", zone="chilled"), L("c2", zone="chilled", occ=True)]
    assert utilization(locs, {}) == {"ambient": {"used": 1, "total": 3, "pct": 33}, "chilled": {"used": 1, "total": 2, "pct": 50}}
    got = utilization(locs, {"p": "a2", "q": "c1"})
    assert got == {"ambient": {"used": 2, "total": 3, "pct": 66}, "chilled": {"used": 2, "total": 2, "pct": 100}}
    for bad in ({"p": "zz"}, {"p": "a1"}, {"p": "a2", "q": "a2"}):
        with pytest.raises(ValueError):
            utilization(locs, bad)
