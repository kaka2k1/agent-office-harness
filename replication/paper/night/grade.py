import sys,json
from pathlib import Path as P
from validate import check
model,arm=sys.argv[1:]
pool={r[0]:r for r in json.load(open('pool.json'))}
for f in sorted((P('/runs')/arm).glob('*.json')):
    r=json.loads(f.read_text())
    k=f.stem
    _,stub,public,hidden,_,_=pool[k]
    code=r['code']
    g=check(code,hidden)[0]
    pub=check(code,public)[0]
    print(json.dumps(dict(id=k,model=model,arm=arm,grade=g,public=pub,accepted=r['accepted'],changed=stub!=code,probe=bool(r.get('probe')),tokens=sum(sum(x) for x in r['usage']),calls=len(r['usage']),seconds=r['wall_s'])),flush=True)
