from pathlib import Path as P
import json
pool={r[0]:r for r in json.load(open('code/pool.json'))}
seen={json.loads(x)['id'] for x in open('code/pilot.jsonl')}
ids=[l.split()[0] for l in open('validation') if l.split()[1:]==['0','0','1','1']]
assert len(set(ids))==len(ids)==52 and len(seen)==133 and not seen.intersection(ids)
for phase,keys in [('pilot',ids[:12]),('eval',ids[12:])]:
    with open(phase+'.jsonl','w') as f:
        for k in keys:
            _,stub,pub,_,_,text=pool[k]
            print(json.dumps(dict(id=k,title=text,seed={'solution.py':stub,'test_spec.py':pub})),file=f)
