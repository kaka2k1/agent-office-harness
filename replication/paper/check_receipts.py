"""Gate 1 (receipt integrity) audit for code_blind7 result files.

For every ACCEPTED run (status ok AND verification_status verified):
  R1  a passing check (`[auto-check] ... passed=True`) appears after the last
      successful edit and before finish  -> otherwise "accept without fresh receipt"
  R2  no pre-existing test file was edited (edited_existing_tests empty) -> tamper
Also reports any run whose status is ok but verification_status is not verified
(should be impossible with the finish gate on).

Usage: python3 check_receipts.py cb7_s42.json cb7_s43.json ...
"""
import ast
import json
import sys

ARM = "E3"  # gate 1 applies to the treatment arm (D0 has no finish gate)
EDIT_TOOLS = ("write_file", "edit_file", "multi_edit", "apply_patch")


def as_list(v):
    if isinstance(v, list):
        return v
    try:
        return ast.literal_eval(v)
    except Exception:
        return []


def audit(row):
    steps = as_list(row.get("steps", []))
    last_edit = -1
    finish = len(steps)
    for i, s in enumerate(steps):
        if s.startswith("[tool] ") and " ok=True" in s and any(f" {t} " in s for t in EDIT_TOOLS):
            last_edit = i
        if s.startswith("[tool] ") and " finish ok=True" in s:
            finish = i
    fresh = any("passed=True" in s and s.startswith("[auto-check]") for s in steps[last_edit + 1:finish])
    probs = []
    if not fresh:
        probs.append("R1 no passing check after last edit")
    if row.get("edited_existing_tests"):
        probs.append(f"R2 edited existing tests {row['edited_existing_tests']}")
    return probs


def main(paths):
    global ARM
    if paths and paths[0].startswith("--arm="):
        ARM = paths.pop(0).split("=", 1)[1]
    n_acc = n_bad = 0
    odd = 0
    for p in paths:
        rows = json.load(open(p))["rows"]
        for key, r in rows.items():
            r = r[0] if isinstance(r, list) else r
            if not key.startswith(ARM + ":"):
                continue
            if r.get("status") == "ok" and r.get("verification_status") != "verified":
                odd += 1
                print(f"{p} {key}: status ok but verification_status={r.get('verification_status')}")
            if r.get("status") == "ok" and r.get("verification_status") == "verified":
                n_acc += 1
                probs = audit(r)
                if probs:
                    n_bad += 1
                    print(f"{p} {key} grade_ok={r.get('grade', {}).get('ok')}: {'; '.join(probs)}")
    print(f"accepted runs audited: {n_acc}; flagged: {n_bad}; ok-but-unverified: {odd}")
    print("GATE 1 receipt integrity:", "PASS" if n_bad == 0 and odd == 0 else "CHECK FLAGGED RUNS")


if __name__ == "__main__":
    main(sys.argv[1:])
