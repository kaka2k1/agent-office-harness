import csv,json,collections,sys
from pathlib import Path
root=Path(sys.argv[1])
rows=list(map(json.loads,open('audit.jsonl')))
q={(x['task'],x['arm'],x['seed']):x for x in csv.DictReader(open(root/'all_runs.csv')) if x['file'].startswith('cb7_')}
for x in csv.DictReader(open(root/'replay.csv')):
    key=x['task'],x['arm'],x['seed']
    if key not in q:continue
    y=q.pop(key)
    rows.append(dict(model='Qwen',probe=x['probe'],accepted=y['ok']==y['verified']=='1',hidden=y['passed']=='1'))
assert not any(y['ok']==y['verified']=='1' for y in q.values())
for model in sorted({x['model'] for x in rows}):
    r=[x for x in rows if x['model']==model and x['accepted']]
    print(model,len(r),collections.Counter((x['hidden'],x['probe']) for x in r),collections.Counter(x.get('seed') for x in r))
