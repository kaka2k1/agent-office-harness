import json,sys
from pathlib import Path as P
from collections import Counter
models=['llama3.1:8b','mistral-nemo:12b','gemma3:12b']
def fetch(phase,m,a):
    rows=list(map(json.loads,open(f'grades/{phase}-{m}-{a}.jsonl')))
    ids=[json.loads(l)['id'] for l in open(phase+'.jsonl')]
    assert Counter(ids)==Counter(x['id'] for x in rows)
    assert all(x['arm']==a and x['model']==m and x['calls'] and x['grade'] in (0,1,2) and (not x['accepted'] or (x['public']==0 and x['changed'])) for x in rows)
    return rows
def summary(v):
    return [sum(r['accepted'] and r['grade']==0 for r in v),sum(r['accepted'] and r['grade']!=0 for r in v),sum(r['tokens'] for r in v)]
def select(scores):
    b=scores['E7']
    ok=[k for k,v in scores.items() if v[0]>=b[0] and v[1]<=b[1] and (v[0]>b[0] or v[1]<b[1])]
    return min(ok or ['E9','E10'],key=lambda k:(-scores[k][0],scores[k][1],scores[k][2],k)),bool(ok)
if __name__=='__main__':
    if len(sys.argv)>1:
        print(*sys.argv[1:],summary(fetch(*sys.argv[1:])))
    else:
        scores={a:summary([r for m in models for r in fetch('pilot',m,a)]) for a in ('E7','E9','E10')}
        arm,qualified=select(scores)
        P('decision.json').write_text(json.dumps(dict(arm=arm,qualified=qualified,pilot=scores)))
        print(arm)
