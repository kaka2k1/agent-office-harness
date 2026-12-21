import json,sys
from collections import Counter
from pathlib import Path
seed,model,arm=sys.argv[1:]
p=Path('grades',f'{seed}-{model}-{arm}.jsonl')
rows=list(map(json.loads,p.read_text().splitlines()))
assert Counter(x['id'] for x in rows)==Counter(Path('eval.ids').read_text().split())
assert all(x['arm']==arm and x['model']==model and x['calls']>0 for x in rows)
print(seed,model,arm,len(rows),'pass',sum(not x['grade'] for x in rows),'accepted pass',sum(x['accepted'] and not x['grade'] for x in rows),'review',sum(bool(x['error']) or x['grade'] not in (0,1,2) for x in rows),'strict accepted pass',sum(x['accepted'] and not x['grade'] and x['plus'] in (None,0) for x in rows))
