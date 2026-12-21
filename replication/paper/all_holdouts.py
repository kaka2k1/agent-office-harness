from pathlib import Path
import csv, json, random
from collections import Counter

root = Path(__file__).resolve().parent
rows = list(csv.DictReader((root / "all_runs.csv").open()))
assert len(rows) == 1200
for suite, arms in enumerate(
    [("D0", "E0"), ("D0", "E1"), ("D0", "E2"), ("D0", "E3"), ("E3", "E5")], 4
):
    d = root if suite == 7 else root / f"cb{suite}"
    ids = sorted(
        json.loads(l)["id"] for l in (d / "tasks.jsonl").read_text().splitlines()
    )
    records = [x for x in rows if x["file"].startswith(f"cb{suite}_")]
    pairs = {(x["task"], int(x["seed"]), x["arm"]): x for x in records}
    assert len(set(ids)) == 40 and len(pairs) == len(records) == 240
    if suite == 7:
        for x in csv.DictReader((root / "runs.csv").open()):
            r = pairs[x["task"], int(x["seed"]), x["arm"]]
            assert all(
                x[k] == r[k] for k in ["ok", "verified", "passed", "tokens", "seconds"]
            )

    def totals(t, a):
        v = [pairs[t, i, a] for i in (42, 43, 44)]
        return [
            sum(int(x["passed"]) * int(x["ok"]) * int(x["verified"]) for x in v),
            sum(int(x["passed"]) * int(x["ok"]) for x in v),
            sum(int(x["passed"]) for x in v),
            sum(int(x["verified"]) * int(x["ok"]) for x in v),
        ]

    w = [[totals(t, a) for t in ids] for a in arms]
    print(
        suite,
        arms,
        "verified pass, ok pass, hidden pass, accepted",
        [list(map(sum, zip(*z))) for z in w],
    )
    v = json.loads((d / "validation.json").read_text())
    assert sorted(x["id"] for x in v) == ids and all(x["status"] == "OK" for x in v)
    print(
        "tests",
        sum(x["tests"] for x in v),
        "seed failures",
        sum(int(x["seed_fails"]) for x in v if x["seed_fails"] != "-"),
    )
    rng = random.Random(0)
    draws = [[rng.choice(range(40)) for _ in range(40)] for _ in range(10000)]
    for j in range(3):
        diffs = [y[j] - x[j] for x, y in zip(*w)]
        boot = sorted(sum(diffs[k] for k in draw) for draw in draws)
        print(
            "difference and CI",
            [round(x / 1.2, 1) for x in [sum(diffs), boot[249], boot[9749]]],
        )
