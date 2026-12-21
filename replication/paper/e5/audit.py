import json,subprocess,sys,tempfile
from pathlib import Path
for t in map(json.loads,open('cb7.jsonl')):
    with tempfile.TemporaryDirectory() as tmp:
        for k,v in (t.get('seed') or {}).items():
            file=Path(tmp,k);file.parent.mkdir(parents=True,exist_ok=True);file.write_text(v)
        p=subprocess.run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider'],cwd=tmp,capture_output=True,timeout=15)
        print(t['id'],p.returncode,flush=True)
