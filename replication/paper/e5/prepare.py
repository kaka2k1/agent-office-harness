"""Create disjoint public examples and withheld grading suites. Never mount answers in agent containers."""
import ast, doctest, gzip, hashlib, json, random, sys
from pathlib import Path
he,mb=map(Path,sys.argv[1:])
assert hashlib.sha256(he.read_bytes()).hexdigest()=='b796127e635a67f93fb35c04f4cb03cf06f38c8072ee7cee8833d7bee06979ef'
assert hashlib.sha256(mb.read_bytes()).hexdigest()=='ca95deaa9a01ef0a6f439f88bcf0dd3db3563d22f22aad6cae04ebb9a8d8c8e9'
def candidates():
    for t in map(json.loads,gzip.open(he)):
        p=t['prompt']
        try:
            doc=ast.get_docstring(ast.parse(p).body[-1])
            if not doc or not doctest.DocTestParser().get_examples(doc): continue
        except (SyntaxError,ValueError,TypeError): continue
        public="import doctest, solution\ndef test_example():\n    result=doctest.testmod(solution, verbose=False)\n    assert result.attempted and not result.failed\n"
        # Keep example text independent of the generated docstring.
        public="import doctest, solution\ndef test_example():\n    t=doctest.DocTestParser().get_doctest("+repr(doc)+",vars(solution).copy(),'spec','spec',0)\n    r=doctest.DocTestRunner().run(t)\n    assert r.attempted and not r.failed\n"
        yield 'he'+t['task_id'].split('/')[-1],p+'    raise NotImplementedError\n',public,t['test']+'\nfrom solution import '+t['entry_point']+'\ndef test_oracle():\n    check('+t['entry_point']+')\n',p+t['canonical_solution'],p
    for t in json.loads(mb.read_text()):
        tests=t['test_list']
        if len(tests)<3:continue
        try:
            fn=next(f for f in ast.parse(t['code']).body if isinstance(f,ast.FunctionDef))
        except (SyntaxError,StopIteration):continue
        sig='def '+fn.name+'('+ast.unparse(fn.args)+'):\n    raise NotImplementedError\n'
        def suite(ts):
            return 'from solution import *\n'+'\n'.join(t['test_imports'])+'\ndef test_examples():\n'+''.join('    '+x+'\n' for x in ts)
        yield 'mb'+str(t['task_id']),sig,suite(tests[:1]),suite(tests[1:]),t['code'],t['prompt']
rows=list(candidates())
random.Random(20261220).shuffle(rows)
Path('pool.json').write_text(json.dumps(rows))
