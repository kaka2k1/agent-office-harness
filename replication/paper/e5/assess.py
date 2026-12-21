import json,sys
from collections import Counter
from pathlib import Path
rows=list(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))
tasks=[json.loads(x)['id'] for x in open(sys.argv[2]+'.jsonl')]
assert Counter((x['id'],x['arm']) for x in rows)==Counter((k,a) for k in tasks for a in ('D0','E5'))
assert all(not r['error'] and r['calls']>0 and r['grade'] in (0,1,2) for r in rows)
for a in ('D0','E5'):
    v=[r for r in rows if r['arm']==a]
    print(sys.argv[1],a,'n',len(v),'accepted_pass',sum(r['accepted'] and not r['grade'] for r in v),'hidden_pass',sum(not r['grade'] for r in v),'false_accept',sum(r['accepted'] and bool(r['grade']) for r in v),'changed',sum(r['changed'] for r in v))
    assert any(r['changed'] for r in v)
