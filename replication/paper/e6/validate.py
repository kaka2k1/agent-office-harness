import json,subprocess,sys,tempfile,collections
from pathlib import Path
def check(code,suite):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'solution.py').write_text(code)
        (d/'test_spec.py').write_text(suite)
        try:
            p=subprocess.run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider','test_spec.py'],cwd=d,capture_output=True,timeout=6)
            return p.returncode, p.stdout.decode(errors='replace').splitlines()[-1:] 
        except subprocess.TimeoutExpired:return 124,[]
if __name__=='__main__':
    counts=collections.Counter()
    for k,seed,public,hidden,ref,_ in json.load(open('pool.json')):
        if k in {json.loads(x)["id"] for f in ("pilot.jsonl","eval.jsonl") for x in open(f)}: continue
        if counts[k[:2]]>=24:continue
        codes=[check(code,suite)[0] for code in (ref,seed) for suite in (public,hidden)]
        if codes==[0,0,1,1]:counts[k[:2]]+=1
        print(k,*codes,flush=True)
        if sum(counts.values())==48:break
