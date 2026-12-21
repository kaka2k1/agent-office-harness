"""Reproduce CB7 test collection errors from final Python files in temporary directories."""
import json, re, subprocess, sys, tempfile
from pathlib import Path
tasks={t['id']:t for t in map(json.loads,open('cb7.jsonl'))}
for m in sys.argv[1:]:
    rows=json.load(open('/runs/'+m+'.json'))['rows']
    assert len(rows)==80
    for r in rows.values():
        if 'error' not in r['grade']['summary']:continue
        key,arm=r['id'],r['arm']
        ws=Path('/runs',m,arm,key)
        with tempfile.TemporaryDirectory() as tmp:
            for f in ws.rglob('*.py'):
                if f.is_symlink():continue
                target=Path(tmp,f.relative_to(ws))
                target.parent.mkdir(exist_ok=True,parents=True)
                target.write_bytes(f.read_bytes())
            Path(tmp,'test_hidden_bench.py').write_text(tasks[key]['hidden_test'])
            try:
                p=subprocess.run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider','test_hidden_bench.py'],cwd=tmp,capture_output=True,timeout=10)
                names=re.findall(r'^E\s+([A-Za-z.]+(?:Error|Exception)):',p.stdout.decode(errors='replace'),re.M)
                reason=names[-1] if names else 'unclassified'
                code=p.returncode
            except subprocess.TimeoutExpired:
                reason='timeout'
                code=124
            print(json.dumps(dict(model=m,id=key,arm=arm,reason=reason,code=code)),flush=True)
