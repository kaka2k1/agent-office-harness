"""Offline, deterministic first-order mutation audit. No production code is modified."""

import ast, concurrent.futures, csv, hashlib, json, os, resource, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OPS = {
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
}


def cases():
    for n in range(4, 9):
        d = ROOT if n == 7 else ROOT / f"cb{n}"
        for line in (d / "tasks.jsonl").read_text().splitlines():
            t = json.loads(line)
            folder = d / "reference" / t["id"]
            files = sorted(
                p for p in folder.glob("*.py") if not p.name.startswith("test")
            )
            assert len(files) == 1, (t["id"], files)
            source = files[0].read_text()
            tree = ast.parse(source)

            def row(key, code):
                return t["id"], key, files[0].name, code, t["hidden_test"]

            yield row("control", ast.unparse(tree))
            changes = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Compare):
                    for j, op in enumerate(node.ops):
                        if type(op) in OPS:
                            key = f"{node.lineno}.{node.col_offset}.{j}.{type(op).__name__}"
                            changes.append(
                                (
                                    hashlib.sha256(
                                        (t["id"] + "/" + key).encode()
                                    ).hexdigest(),
                                    key,
                                    node,
                                    j,
                                    op,
                                )
                            )
            for _, key, node, j, op in sorted(changes, key=lambda x: x[0])[:5]:
                node.ops[j] = OPS[type(op)]()
                code = ast.unparse(tree)
                node.ops[j] = op
                yield row(key, code)


def run(item):
    task, key, filename, source, tests = item
    with tempfile.TemporaryDirectory() as f:
        p = Path(f)
        (p / filename).write_text(source)
        (p / "test_hidden.py").write_text(tests)
        try:
            r = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    'import resource; resource.setrlimit(resource.RLIMIT_AS,(768<<20,768<<20)); import pytest,sys;sys.exit(pytest.main(["-q","-x","-p","no:cacheprovider","--tb=no","test_hidden.py"]))',
                ],
                cwd=f,
                env={
                    "PATH": os.environ["PATH"],
                    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
                    "PYTHONHASHSEED": "0",
                    "PYTHONDONTWRITEBYTECODE": "1",
                },
                timeout=8,
                capture_output=True,
            )
            result = {0: "pass", 1: "fail"}.get(r.returncode, "error")
            if b"MemoryError" in r.stdout + r.stderr:
                result = "resource"
            if result == "error":
                print(task, key, r.stdout[-160:], r.stderr[-120:], flush=True)
        except subprocess.TimeoutExpired:
            result = "timeout"
    return task, key, result


if __name__ == "__main__":
    with (
        concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool,
        open("mutation.csv", "w") as f,
    ):
        w = csv.writer(f)
        w.writerow(["task", "change", "result"])
        for row in pool.map(run, cases()):
            w.writerow(row)
            f.flush()
