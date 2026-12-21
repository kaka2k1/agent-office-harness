"""Summarize all candidate outcomes and exercise the new probes against surviving mutants."""

from collections import Counter
import csv, hashlib, json, base64
from robustness import table, runs
from mutation import cases
from replay import execute
from pathlib import Path

root = Path(__file__).resolve().parent


def check():
    t = table("replay.csv")
    arms = {(x["task"], x["arm"], x["seed"]): x for x in t}
    assert len(t) == len(arms) == 274
    assert (
        sum(r["arm"] == "ref" and r["hidden"] == r["probe"] == "pass" for r in t) == 40
    )
    for n, i, a, s in map(
        json.loads, (root / "modules.jsonl").read_text().splitlines()
    ):
        assert (
            hashlib.sha256(base64.b64decode(s)).hexdigest()
            == arms[n, a, str(i)]["sha256"]
        )
    c = Counter()
    for r in runs:
        if not r["file"].startswith("cb7"):
            continue
        v = arms.get((r["task"], r["arm"], r["seed"]))
        if v is None:
            assert not r["passed_int"]
            c["absent"] += 1
            continue
        c["hidden_" + v["hidden"]] += 1
        if v["hidden"] in ("pass", "fail"):
            assert (v["hidden"] == "pass") == bool(r["passed_int"])
        c["original_pass_and_probe_fail"] += int(
            r["passed_int"] and v["probe"] != "pass"
        )
        c["original_fail_and_probe_pass"] += int(
            not r["passed_int"] and v["probe"] == "pass"
        )
    print(c)
    survived = {
        (x["task"], x["change"])
        for x in table("mutation.csv")
        if x["task"].startswith("b7-")
        and x["result"] == "pass"
        and x["change"] != "control"
    }
    res = []
    for task, change, _, code, _ in cases():
        if (task, change) in survived:
            res.append(execute((task, 0, change, code.encode())))
    assert len(res) == len(survived) and all(r[4] == "pass" for r in res)
    print("Survivors checked by probes", Counter(r[5] for r in res))
    for r in res:
        if r[5] != "pass":
            print(r[0], r[2], r[5])


if __name__ == "__main__":
    check()
