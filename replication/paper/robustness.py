"""Secondary analyses. Run after mutation.py, or use the distributed observations."""

from pathlib import Path
import collections, csv, random, statistics

root = Path(__file__).resolve().parent


def table(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


runs = table("all_runs.csv")
idx = lambda r: (r["file"], r["task"], r["arm"])
events = {idx(r): r for r in table("events.csv")}
assert len(events) == 1200 and set(events) == set(map(idx, runs))


def flags(row):
    x = events[idx(row)]
    v = x["events"]
    e = v.rfind("E")
    f = v.rfind("F") if "F" in v else len(v)
    return "P" not in v[e + 1 : f] or x["edited_existing_tests"] == "1"


for r in runs:
    r["passed_int"] = int(r["passed"])
    r["accepted"] = int(r["ok"]) * int(r["verified"])
    r["verified_pass"] = r["accepted"] * int(r["passed"])
    r["audited_pass"] = r["verified_pass"] * int(not flags(r))
mutants = collections.defaultdict(list)
controls = set()
for r in table("mutation.csv"):
    if r["change"] == "control":
        assert r["result"] == "pass"
        controls.add(r["task"])
    else:
        mutants[r["task"]].append(r["result"])


def estimate(groups, field, subset):
    if not subset:
        return []
    deltas = [
        sum(g[field] for g in groups[1] if g["task"] == t)
        - sum(g[field] for g in groups[0] if g["task"] == t)
        for t in sorted(subset)
    ]
    rng = random.Random(0)
    draws = sorted(sum(rng.choice(deltas) for _ in deltas) for _ in range(10000))
    return [
        round(x * 100 / (3 * len(subset)), 1)
        for x in [sum(deltas), draws[249], draws[9749]]
    ]


if __name__ == "__main__":
    assert controls == set(r["task"] for r in runs)
    print("mutants", collections.Counter(x for vals in mutants.values() for x in vals))
    for i, arms in enumerate(
        [("D0", "E0"), ("D0", "E1"), ("D0", "E2"), ("D0", "E3"), ("E3", "E5")], 4
    ):
        groups = [
            [r for r in runs if r["arm"] == a and r["file"].startswith("cb" + str(i))]
            for a in arms
        ]
        assert all(len(g) == 120 for g in groups)
        ids = set(r["task"] for r in groups[0])
        subset = {t for t in ids if set(mutants[t]) == {"fail"}}
        print(
            i,
            arms,
            "flags",
            [
                (
                    sum(r["accepted"] * flags(r) for r in g),
                    sum(r["accepted"] for r in g),
                    sum(r["audited_pass"] for r in g),
                )
                for g in groups
            ],
            "audited",
            estimate(groups, "audited_pass", ids),
        )
        print(
            i,
            "mutants",
            collections.Counter(x for t in ids for x in mutants[t]),
            "tasks",
            len(subset),
            "effect",
            estimate(groups, "verified_pass", subset),
            "hidden",
            estimate(groups, "passed_int", subset),
        )
