"""Run only in a disposable, network-isolated container. Selects C1 tasks in frozen order."""
import json, subprocess, sys, tempfile
from pathlib import Path

def check(code, suite, timeout=6):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / 'solution.py').write_text(code)
        (d / 'test_spec.py').write_text(suite)
        try:
            p = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'test_spec.py'],
                               cwd=d, capture_output=True, timeout=timeout)
            return p.returncode, p.stdout.decode(errors='replace').splitlines()[-1:]
        except subprocess.TimeoutExpired:
            return 124, []

PLUS_TIMEOUT = 30
CAP = {'he': 10, 'mb': 150}

if __name__ == '__main__':
    n = {'he': 0, 'mb': 0}
    for k, seed, public, hidden, ref, spec, plus in json.load(open('cand.json')):
        kind = k[:2]
        if n[kind] >= CAP[kind]:
            continue
        codes = [check(c, s)[0] for c in (ref, seed) for s in (public, hidden)]
        want = [0, 0, 1, 1]
        if plus is not None:
            codes += [check(ref, plus, PLUS_TIMEOUT)[0], check(seed, plus, PLUS_TIMEOUT)[0]]
            want += [0, 1]
        ok = codes == want
        n[kind] += ok
        print(k, *codes, 'ok' if ok else 'skip', flush=True)
        if n == CAP:
            break
