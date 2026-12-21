import pytest

from rollout import compare_versions, parse_version, plan_rollout, rollout_progress


def dev(i, version, ring=1, online=True):
    return {"id": i, "version": version, "online": online, "ring": ring}


FLEET = [
    dev("c1", "1.0.0", 0),
    dev("c2", "1.9.0", 0),
    dev("r1_a", "1.9.5", 1),
    dev("r1_b", "1.10.0", 1),
    dev("r1_c", "1.2", 1),
    dev("r1_d", "1.9.9", 1, online=False),
    dev("r2_a", "1.0", 2),
    dev("r2_b", "1.0", 2),
    dev("r2_c", "1.0", 2),
]


def test_parse_version():
    assert parse_version("1.10.0") == (1, 10, 0)
    assert parse_version("3") == (3,)
    assert parse_version("007.01") == (7, 1)


@pytest.mark.parametrize("bad", ["", "1..2", "1.", ".1", "a.b", "1.-2", "1.2-beta", "1 .2", "١.2"])
def test_parse_version_rejects(bad):
    with pytest.raises(ValueError):
        parse_version(bad)


def test_compare_numeric_not_lexicographic():
    assert compare_versions("1.10", "1.9") == 1
    assert compare_versions("1.9", "1.10") == -1
    assert compare_versions("2.0.0", "10.0.0") == -1
    assert compare_versions("1.2.3", "1.2.3") == 0


def test_compare_pads_with_zero():
    assert compare_versions("1.2", "1.2.0") == 0
    assert compare_versions("1.2.0", "1.2") == 0
    assert compare_versions("1.2", "1.2.1") == -1
    assert compare_versions("1.2.1", "1.2") == 1
    assert compare_versions("3", "3.0.0.0") == 0
    assert compare_versions("1", "1.0.0.1") == -1


def test_plan_rollout_rings_never_mixed():
    plan = plan_rollout(FLEET, "1.10.0", 30)
    # 7 eligible devices, ceil(7*30/100) = 3 per batch
    assert plan["batches"] == [["c1", "c2"], ["r1_a", "r1_c"], ["r2_a", "r2_b", "r2_c"]]
    assert plan["deferred"] == ["r1_d"]
    assert plan["skipped"] == 1


def test_plan_rollout_ceil_batch_size_and_split_within_ring():
    plan = plan_rollout(FLEET, "1.10.0", 20)  # ceil(1.4) = 2
    assert plan["batches"] == [["c1", "c2"], ["r1_a", "r1_c"], ["r2_a", "r2_b"], ["r2_c"]]
    plan = plan_rollout(FLEET, "1.10.0", 1)   # ceil(0.07) = 1
    assert [len(b) for b in plan["batches"]] == [1] * 7


def test_plan_rollout_full_batch_still_split_by_ring():
    plan = plan_rollout(FLEET, "1.10.0", 100)
    assert plan["batches"] == [["c1", "c2"], ["r1_a", "r1_c"], ["r2_a", "r2_b", "r2_c"]]


def test_plan_rollout_exact_multiple_does_not_round_up():
    devs = [dev("d%d" % i, "1.0", 0) for i in range(10)]
    plan = plan_rollout(devs, "2.0", 50)  # exactly 5 per batch
    assert [len(b) for b in plan["batches"]] == [5, 5]
    plan = plan_rollout(devs, "2.0", 30)
    assert [len(b) for b in plan["batches"]] == [3, 3, 3, 1]


def test_plan_rollout_max_batch_and_sorting():
    devs = [dev("z", "1.0", 0), dev("b", "1.0", 0), dev("m", "1.0", 0), dev("a", "1.0", 1)]
    plan = plan_rollout(devs, "1.1", 100, max_batch=2)
    assert plan["batches"] == [["b", "m"], ["z"], ["a"]]
    plan = plan_rollout(devs, "1.1", 25, max_batch=5)
    assert plan["batches"] == [["b"], ["m"], ["z"], ["a"]]


def test_plan_rollout_never_downgrades_and_counts_skipped_offline():
    devs = [dev("new", "2.0", 0), dev("newer_off", "3.1.4", 0, online=False), dev("old_off", "0.9", 0, online=False)]
    plan = plan_rollout(devs, "2.0.0", 50)
    assert plan == {"batches": [], "deferred": ["old_off"], "skipped": 2}
    assert plan_rollout([], "1.0", 10) == {"batches": [], "deferred": [], "skipped": 0}


def test_plan_rollout_deferred_sorted():
    devs = [dev("q", "1", 0, online=False), dev("c", "1", 0, online=False), dev("k", "1", 0)]
    plan = plan_rollout(devs, "2", 100)
    assert plan["deferred"] == ["c", "q"] and plan["batches"] == [["k"]]


@pytest.mark.parametrize("kwargs", [
    {"batch_pct": 0}, {"batch_pct": 101}, {"batch_pct": 10.5}, {"batch_pct": True},
    {"batch_pct": 10, "max_batch": 0}, {"batch_pct": 10, "max_batch": 1.5},
])
def test_plan_rollout_validation(kwargs):
    with pytest.raises(ValueError):
        plan_rollout(FLEET, "1.10.0", **kwargs)


def test_plan_rollout_bad_versions():
    with pytest.raises(ValueError):
        plan_rollout(FLEET, "1.x", 10)
    with pytest.raises(ValueError):
        plan_rollout([dev("a", "oops")], "1.0", 10)


def test_rollout_progress():
    r = rollout_progress(FLEET, "1.10.0")
    assert r == {"updated": 1, "pending": 7, "offline_pending": 1, "percent": 11.1}
    r = rollout_progress(FLEET, "1.0")
    assert r == {"updated": 9, "pending": 0, "offline_pending": 0, "percent": 100.0}
    assert rollout_progress([], "1.0") == {"updated": 0, "pending": 0, "offline_pending": 0, "percent": 100.0}
