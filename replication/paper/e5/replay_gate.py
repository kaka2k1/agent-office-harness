import tempfile, json, subprocess,sys,hashlib
from pathlib import Path
tasks={t['id']:t for t in map(json.loads,open('cb7.jsonl'))}
seed=dict(v.split() for v in open('seed.tsv'))
for m in sys.argv[1:]:
    rows=json.load(open('/runs/'+m+'.json'))['rows']
    assert len(rows)==80
    for r in rows.values():
        key,arm=r['id'],r['arm']
        t=tasks[key]
        name=Path(t['module']).stem
        src=Path('/runs',m,arm,key,name+'.py')
        raw=r['status']=='ok' and r.get('verification_status')=='verified'
        status='missing'
        code=b''
        if src.is_file() and not src.is_symlink():
            code=src.read_bytes()
            with tempfile.TemporaryDirectory() as tmp:
                Path(tmp,name+'.py').write_bytes(code)
                try:
                    p=subprocess.run([sys.executable,'-I','/app/challenge.py',name],cwd=tmp,capture_output=True,timeout=5)
                    status='pass' if p.returncode==0 and b'PROBE_OK' in p.stdout else 'fail'
                except subprocess.TimeoutExpired:status='timeout'
        print(json.dumps(dict(model=m,id=key,arm=arm,hash=hashlib.sha256(code).hexdigest(),seed=int(seed[key]),probe=status,accepted=raw,hidden=r['grade']['ok'])),flush=True)
