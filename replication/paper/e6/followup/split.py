import json
from pathlib import Path
pool={r[0]:r for r in json.load(open('code/pool.json'))}
order=[s.split()[0] for s in open('validation') if s.split()[1:]==['0','0','1','1']]
for phase,a,b in [('eval',0,20)]:
    rows=[]
    for name in ('he','mb'):
        for key in [k for k in order if k.startswith(name)][a:b]:
            k,seed,public,_,_,spec=pool[key]
            rows.append(dict(id=k,title=spec,module='solution.py',done_criteria='Implement the specified Python function in solution.py. Keep the public tests unchanged. Use pytest for verification.',seed={'solution.py':seed,'test_spec.py':public}))
    assert len(rows)==len(order) and len(rows)>=20
    Path(phase+'.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in rows))
