"""Replay in disposable Linux namespaces, no network, read-only interpreter and task."""

import base64, csv, json, sys, os, hashlib, subprocess, tempfile, concurrent.futures
from pathlib import Path

root = Path(__file__).resolve().parent


def execute(row):
    name, seed, arm, code = row
    x = spec[name]
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        (p / x["module"]).write_bytes(code)
        (p / "test_hidden.py").write_text(x["hidden_test"])
        (p / "challenge.py").write_bytes((root / "challenge.py").read_bytes())
        cmd = [
            "bwrap",
            "--unshare-all",
            "--die-with-parent",
            "--new-session",
            "--ro-bind",
            "/usr",
            "/usr",
            "--ro-bind",
            "/lib",
            "/lib",
            "--ro-bind",
            "/lib64",
            "/lib64",
            "--ro-bind",
            sys.base_prefix,
            sys.base_prefix,
            "--proc",
            "/proc",
            "--dev",
            "/dev",
            "--tmpfs",
            "/tmp",
            "--ro-bind",
            d,
            "/work",
            "--chdir",
            "/work",
            sys.executable,
            "-B",
        ]

        def run(args, challenge):
            try:
                r = subprocess.run(
                    cmd + args,
                    env=dict(
                        PATH="/usr/bin:/bin",
                        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
                        PYTHONHASHSEED="0",
                        HOME="/tmp",
                    ),
                    capture_output=True,
                    timeout=12,
                )
            except subprocess.TimeoutExpired:
                return "timeout"
            if r.returncode == 0 and (not challenge or b"PROBE_OK" in r.stdout):
                return "pass"
            if r.returncode == 1 and not r.stderr.startswith(b"bwrap:"):
                return "fail"
            return "error"

        return [
            name,
            seed,
            arm,
            hashlib.sha256(code).hexdigest(),
            run(
                ["-m", "pytest", "-q", "-p", "no:cacheprovider", "test_hidden.py"],
                False,
            ),
            run(["challenge.py", x["module"][:-3]], True),
        ]


spec = {t["id"]: t for t in map(json.loads, (root / "tasks.jsonl").open())}
if __name__ == "__main__":
    assert (
        hashlib.sha256((root / "challenge.py").read_bytes()).hexdigest()
        == (root / "challenge.lock").read_text().split()[0]
    )
    cases = [
        (n, 0, "ref", (root / "reference" / n / t["module"]).read_bytes())
        for n, t in spec.items()
    ]
    cases.extend(
        (n, i, a, base64.b64decode(src))
        for n, i, a, src in map(json.loads, open(sys.argv[1]))
    )
    with concurrent.futures.ThreadPoolExecutor(4) as pool, open("replay.csv", "w") as f:
        w = csv.writer(f)
        w.writerow("task seed arm sha256 hidden probe".split())
        for r in pool.map(execute, cases):
            w.writerow(r)
            f.flush()
