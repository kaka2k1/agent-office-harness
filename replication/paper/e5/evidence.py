"""E5 for single-module tasks. All suites run outside the generating agent."""
import hashlib, json, os
from pathlib import Path
from validate import check

def evaluate(seed, candidate, public, original_accepted, run=check):
    digest=hashlib.sha256(candidate.encode()).hexdigest()
    result=dict(accepted=False,digest=digest)
    if candidate==seed:
        return dict(result,reason="unchanged")
    if not public.strip():
        return dict(result,reason="empty")
    # Require actual test failure on the seed. Collection failure, no tests
    # and timeouts are not evidence that a regression has been detected.
    red,log=run(seed,public)
    if red!=1 or not log or "failed" not in log[-1]:
        return dict(result,reason="uninformative",red=red)
    green,log=run(candidate,public)
    if green!=0 or not log or "passed" not in log[-1]:
        return dict(result,reason="unverified",green=green)
    return dict(result,accepted=bool(original_accepted),reason="verified" if original_accepted else "unfinished")

def main():
    import sys
    model=sys.argv[1]
    data=json.loads(Path('/runs/results.json').read_text())
    items={r[0]:r for r in json.loads(Path('pool.json').read_text())}
    for r in data['rows'].values():
        key,arm=r['id'],r['arm']
        _,seed,public,hidden,_,_=items[key]
        assert arm in ('D0','E5') and key.isalnum()
        ws=Path('/runs/work',arm,key)
        f=ws/'solution.py'
        assert not f.is_symlink() and f.resolve().is_relative_to(Path('/runs/work'))
        code=f.read_text() if f.exists() else ''
        raw=r['status']=='ok' and r.get('verification_status')=='verified'
        ev=evaluate(seed,code,public,raw)
        # Fresh directory contains only solution.py and the frozen oracle.
        grade,log=check(code,hidden)
        print(json.dumps(dict(model=model,arm=arm,id=key,raw=raw,
            accepted=raw if arm=='D0' else ev['accepted'],evidence=ev,
            grade=grade,summary=log,changed=code!=seed,error=r.get('error'),
            calls=r['telemetry']['calls'],tokens=r['telemetry']['prompt_tokens'],
            runtime=r['wall_s'])),flush=True)
if __name__=='__main__':main()
