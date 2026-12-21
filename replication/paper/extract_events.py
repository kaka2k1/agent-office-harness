"""Run against the archived result JSONs. Emit only task IDs and event classes."""

import ast, csv, json, sys
from pathlib import Path


def events(r):
    steps = r.get("steps", [])
    if isinstance(steps, str):
        steps = ast.literal_eval(steps)
    out = []
    for s in steps:
        if s.startswith("[tool] ") and " ok=True" in s:
            if any(
                " " + t + " " in s
                for t in ("write_file", "edit_file", "multi_edit", "apply_patch")
            ):
                out.append("E")
            if " finish ok=True" in s:
                out.append("F")
        if s.startswith("[auto-check]") and "passed=True" in s:
            out.append("P")
        if s.startswith("[auto-check]") and "passed=False" in s:
            out.append("N")
    return "".join(out)


if __name__ == "__main__":
    w = csv.writer(sys.stdout)
    w.writerow("file task arm events steps_kept edited_existing_tests".split())
    for folder in sys.argv[1:]:
        for f in sorted(Path(folder).glob("cb[45678]_s4*.json")):
            if "aborted" in f.name:
                continue
            for k, r in json.loads(f.read_text())["rows"].items():
                a, t = k.split(":", 1)
                w.writerow(
                    [
                        f.name,
                        t,
                        a,
                        events(r),
                        len(r["steps"]),
                        int(bool(r.get("edited_existing_tests"))),
                    ]
                )
