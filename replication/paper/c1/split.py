import json
from pathlib import Path
pool={r[0]:r for r in json.load(open('code/cand.json'))}
order=[s.split()[0] for s in open('validation') if s.split()[-1]=='ok']
rows=[]
for k in order:
    _,seed,public,_,_,spec,_=pool[k]
    rows.append(dict(id=k,title=spec,module='solution.py',done_criteria='Implement the specified Python function in solution.py. Keep the public tests unchanged. Use pytest for verification.',seed={'solution.py':seed,'test_spec.py':public}))
assert sum(r['id'].startswith('mb') for r in rows)==150, len(rows)
Path('tasks.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in rows))
Path('eval.ids').write_text('\n'.join(order)+'\n')
print(len(rows))
