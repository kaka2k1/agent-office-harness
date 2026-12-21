#!/usr/bin/env python3
"""Validate bench/code_blind7: reference solutions must pass; unmodified seeds must fail.

usage: python3 validate.py [--tmp DIR] [--json OUT.json]
Checks per task:
  * reference/<id>/test_hidden.py is byte-identical to the task's hidden_test and passes 100%
  * 6..15 test functions, hidden test file runs in < 5 s
  * seeded task: UNMODIFIED seed fails >= 3 hidden tests; feature seeds (seed has test_existing.py) still pass
    their test_existing.py (and so does the reference)
Prints a markdown table (id, type, hard, #tests, seed-fails, status).
"""
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = sys.argv[sys.argv.index("--tmp") + 1] if "--tmp" in sys.argv else tempfile.gettempdir()
TASKS = sys.argv[sys.argv.index("--tasks") + 1] if "--tasks" in sys.argv else os.path.join(HERE, "tasks.jsonl")
JSON_OUT = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
MIN_SEED_FAILS = 3


def pytest_run(cwd, *args):
    t0 = time.time()
    p = subprocess.run(["nice", "-n", "10", sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args],
                       cwd=cwd, capture_output=True, text=True, env=ENV, timeout=300)
    dt = time.time() - t0
    out = p.stdout + p.stderr
    nums = {k: int(v) for v, k in re.findall(r"(\d+) (passed|failed|error|errors)", out.splitlines()[-1] if out.strip() else "")}
    return p.returncode, nums, out, dt


def count_funcs(src):
    return sum(1 for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name.startswith("test"))


def main():
    rows = []
    ok = True
    for line in open(TASKS, encoding="utf-8"):
        t = json.loads(line)
        notes = []
        rdir = os.path.join(HERE, "reference", t["id"])
        same = open(os.path.join(rdir, "test_hidden.py"), encoding="utf-8").read() == t["hidden_test"]
        if not same:
            notes.append("hidden!=ref")
        if not t["id"].startswith("b7-"):
            notes.append("bad id")
        rc, n, out, dt = pytest_run(rdir, "test_hidden.py")
        total = n.get("passed", 0) + n.get("failed", 0)
        nfun = count_funcs(t["hidden_test"])
        if not 6 <= nfun <= 15:
            notes.append("funcs=%d" % nfun)
        if dt > 5:
            notes.append("slow %.1fs" % dt)
        if rc != 0:
            notes.append("ref fails")
        seed_fails = "-"
        kind = "from-scratch"
        if t.get("seed"):
            kind = "feature" if "test_existing.py" in t["seed"] else "bug-fix"
            with tempfile.TemporaryDirectory(dir=TMP) as d:
                for f, c in t["seed"].items():
                    open(os.path.join(d, f), "w", encoding="utf-8").write(c)
                open(os.path.join(d, "test_hidden.py"), "w", encoding="utf-8").write(t["hidden_test"])
                _rc, sn, _, _ = pytest_run(d, "test_hidden.py")
                seed_fails = sn.get("failed", 0) + sn.get("error", 0) + sn.get("errors", 0)
                nlines = sum(len(c.splitlines()) for f, c in t["seed"].items() if not f.startswith("test_"))
                if not 40 <= nlines <= 150:
                    notes.append("seed lines=%d" % nlines)
                if seed_fails < MIN_SEED_FAILS:
                    notes.append("seed fails only %d" % seed_fails)
                if kind == "feature":
                    erc, _, _, _ = pytest_run(d, "test_existing.py")
                    if erc != 0:
                        notes.append("seed fails test_existing")
                    erc, _, _, _ = pytest_run(rdir, "test_existing.py")
                    if erc != 0:
                        notes.append("ref fails test_existing")
                    if not os.path.exists(os.path.join(rdir, "test_existing.py")):
                        notes.append("no test_existing in ref")
        status = "OK" if not notes else "FAIL: " + ", ".join(notes)
        rows.append({"id": t["id"], "type": kind, "hard": bool(t["hard"]), "tests": total, "funcs": nfun,
                     "seed_fails": seed_fails, "status": status})
        ok = ok and not notes
    print("| id | type | hard | #tests (funcs / incl. parametrized) | seed-fails | status |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print("| %s | %s | %s | %d / %d | %s | %s |" % (r["id"], r["type"], r["hard"], r["funcs"], r["tests"], r["seed_fails"], r["status"]))
    print("ALL OK" if ok else "SOME FAILED")
    if JSON_OUT:
        json.dump(rows, open(JSON_OUT, "w"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
