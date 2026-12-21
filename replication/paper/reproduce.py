"""Run with Python 3.10+ in the extracted supplement."""

from pathlib import Path
from collections import Counter
import csv, json, math, random, statistics as st

base = Path(__file__).resolve().parent
rows = list(csv.DictReader((base / "runs.csv").open()))
tasks = sorted(x["id"] for x in json.loads((base / "validation.json").read_text()))
assert len(tasks) == len(set(tasks)) == 40 and len(rows) == 240
idx = {(x["task"], int(x["seed"]), x["arm"]): x for x in rows}


def score(x):
    h = int(x["passed"])
    o = int(x["ok"])
    a = o * int(x["verified"])
    return [a * h, o * h, h, (1 - a) * h, a * (1 - h), a]


def cluster(t, a):
    return [sum(v) for v in zip(*(score(idx[t, i, a]) for i in (42, 43, 44)))]


arms = ["D0", "E3"]
z = [[cluster(t, a) for t in tasks] for a in arms]
for a, v in zip(arms, z):
    r = [x for x in rows if x["arm"] == a]
    print(a, "verified pass, ok pass, pass, FR, FA, accepted", list(map(sum, zip(*v))))
    print(
        "tokens",
        sum(int(x["tokens"]) for x in r),
        "median seconds",
        st.median(float(x["seconds"]) for x in r),
    )
    if a == "E3":
        assert not any(int(x["receipt_flags"]) * score(x)[5] for x in r)
rng = random.Random(0)
draws = [[rng.choice(range(40)) for _ in range(40)] for _ in range(10000)]
for j in range(5):
    d = [b[j] - a[j] for a, b in zip(*z)]
    boot = sorted(sum(d[k] for k in draw) for draw in draws)
    # Exact two-sided paired sign-flip test on 40 task totals.
    counts = Counter({0: 1})
    for x in d:
        new = Counter()
        for k, n in counts.items():
            new[k + x] += n
            new[k - x] += n
        counts = new
    p = sum(n for k, n in counts.items() if abs(k) >= abs(sum(d))) / 2**40
    print(
        j,
        "delta, 95% CI, leave-one-out range (pp)",
        [round(x / 1.2, 2) for x in (sum(d), boot[249], boot[9749])],
        [round((sum(d) - x) / 1.17, 2) for x in (max(d), min(d))],
        "p",
        p,
    )
v = json.loads((base / "validation.json").read_text())
assert all(t["status"] == "OK" for t in v)
print(
    "tests",
    sum(x["tests"] for x in v),
    "seed failures",
    sum(int(x["seed_fails"]) for x in v if x["seed_fails"] != "-"),
)
s = json.loads((base / "results_50.json").read_text())
a, b = [set(s["arm_" + k]["resolved_ids"]) for k in "ab"]
ids = set((base / "instances.txt").read_text().splitlines())
assert len(ids) == 50 and a | b <= ids
n = len(a ^ b)
print(
    "SWE shared, E3 only, mini only, neither",
    len(a & b),
    len(a - b),
    len(b - a),
    len(ids - (a | b)),
    "McNemar p",
    2 * sum(math.comb(n, i) for i in range(min(len(a - b), len(b - a)) + 1)) / 2**n,
)
