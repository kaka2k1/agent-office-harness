"""From a host with the original workspaces, copy only challenge modules."""

import json, sys, pathlib, base64

p = pathlib.Path(sys.argv[1])
for line in sys.stdin:
    t = json.loads(line)
    for seed in (42, 43, 44):
        for a in ("D0", "E3"):
            f = p / f"cb7_s{seed}" / a / t["id"] / t["module"]
            if (
                f.is_file()
                and not f.is_symlink()
                and f.resolve().is_relative_to(p.resolve())
                and f.stat().st_size < 500000
            ):
                print(
                    json.dumps(
                        [t["id"], seed, a, base64.b64encode(f.read_bytes()).decode()]
                    )
                )
