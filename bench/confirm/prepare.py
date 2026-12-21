"""C1 candidate pool: unused HumanEval/MBPP items in the frozen E5 shuffle order.

Adds a numpy-free MBPP+ (EvalPlus v0.2.0, OriginFmt) suite as a second withheld oracle.
Usage: python3 -I prepare.py code/pool.json MbppPlus-OriginFmt.jsonl.gz used_ids.txt > code/cand.json
Never mount the output in a generation container.
"""
import gzip, hashlib, json, re, sys
from pathlib import Path

pool_f, plus_f, used_f = map(Path, sys.argv[1:])
assert hashlib.sha256(pool_f.read_bytes()).hexdigest() == 'e3772e703b76fd70172f9b13d841e0fc8378f4b3752f8f33e6825cfee1f1bb4d'
assert hashlib.sha256(plus_f.read_bytes()).hexdigest() == '7a5aec547b134fa297ee6c45f829298aa3f58de02547b8d8a5c3d85d9cb10efc'
used = set(re.findall(r'\b(?:he|mb)\d+\b', used_f.read_text()))
assert len(used) == 185, len(used)

SHIM = '''import math
class np:
    class ndarray: pass
    float64 = float
    float32 = float
    @staticmethod
    def allclose(a, b, rtol=1e-07, atol=0.0):
        def norm(x):
            if isinstance(x, (set, frozenset)):
                return sorted(x, key=repr)
            return x
        a, b = norm(a), norm(b)
        if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
            return len(a) == len(b) and all(np.allclose(x, y, rtol, atol) for x, y in zip(a, b))
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
            return math.isclose(a, b, rel_tol=rtol, abs_tol=atol)
        return a == b
'''

plus = {}
for line in gzip.open(plus_f):
    r = json.loads(line)
    t = r['test'].replace('import numpy as np\n', SHIM, 1)
    assert 'import numpy' not in t
    body = '\n'.join('    ' + x for x in t.splitlines())
    plus['mb%d' % r['task_id']] = 'from solution import *\n' + ''.join(i + '\n' for i in r['test_imports']) + 'def test_plus():\n' + body + '\n'

out = []
for k, seed, public, hidden, ref, spec in json.loads(pool_f.read_text()):
    if k in used:
        continue
    if k.startswith('mb') and k not in plus:
        continue  # MBPP items without an EvalPlus suite are not eligible
    out.append([k, seed, public, hidden, ref, spec, plus.get(k)])
json.dump(out, sys.stdout)
print(len(out), sum(k.startswith('he') for k, *_ in out), file=sys.stderr)
