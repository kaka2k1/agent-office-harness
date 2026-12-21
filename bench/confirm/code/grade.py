import hashlib,json,sys
from pathlib import Path
from validate import check
from validate_c1 import check as check_t, PLUS_TIMEOUT
model,arm=sys.argv[1:]
root=Path('/runs')
pool={row[0]:row for row in json.load(open('cand.json'))}
data=json.load(open(root/'results.json'))
assert data['meta']['model']==model
for r in data['rows'].values():
    k=r['id']
    assert r['arm']=='D0' and k.isalnum()
    _,seed,public,hidden,_,_,plus=pool[k]
    if arm=='D0':
        f=root/'work'/'D0'/k/'solution.py'
        assert not f.is_symlink() and f.resolve().is_relative_to(root)
        code=f.read_text(errors='replace') if f.exists() else ''
        accepted=r['status']=='ok' and r.get('verification_status')=='verified'
        extra=dict(error=r.get('error'),runtime=r['wall_s'],calls=r['telemetry']['calls'],
                   input=r['telemetry']['prompt_tokens'],output=r['telemetry']['completion_tokens'])
    else:
        v=json.load(open(root/('E7' if arm=='G' else arm)/(k+'.json')))
        if arm=='G':
            v=dict(v,code=v['initial'],accepted=v['first_pass'] and v['initial']!=seed,usage=v['usage'][:1],repaired=False,wall_s=None)
        code=v['code']
        accepted=v['accepted']
        extra=dict(error=None,runtime=v['wall_s'],calls=len(v['usage']),input=sum(x[0] for x in v['usage']),
                   output=sum(x[1] for x in v['usage']),repaired=v['repaired'],probe=v['probe'] is not None,
                   probe_ok=v['probe_ok'])
        if arm in ('E6','R'):
            extra['input']+=r['telemetry']['prompt_tokens']
            extra['output']+=r['telemetry']['completion_tokens']
            extra['calls']+=r['telemetry']['calls']
            extra['runtime']+=r['wall_s']
        if accepted and check(code,public)[0]!=0:extra['error']='public replay differed'
    extra['public_gate']=code!=seed and check(code,public)[0]==0
    status,_=check(code,hidden)
    extra['plus']=None if plus is None else check_t(code,plus,PLUS_TIMEOUT)[0]
    print(json.dumps(dict(model=model,id=k,arm=arm,accepted=accepted,grade=status,
        changed=seed!=code,digest=hashlib.sha256(code.encode()).hexdigest(),**extra)),flush=True)
