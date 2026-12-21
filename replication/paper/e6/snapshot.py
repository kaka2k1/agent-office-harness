import json,subprocess
from pathlib import Path
p=Path
out={'running':{},'scores':{},'decision':None,'services':{}}
for name in ('e6-initial','e6-study'):
    out['services'][name]=subprocess.getoutput('systemctl --user is-active '+name)
for d in p('out').glob('*'):
    if not d.is_dir():continue
    f=d/'results.json'
    if f.exists():out['running'][d.name+'-D0']=len(json.loads(f.read_text())['rows'])
    for arm in ('E6','E7','E8'):
        if (d/arm).is_dir():out['running'][d.name+'-'+arm]=len(list((d/arm).glob('*.json')))
for f in p('grades').glob('*.jsonl'):
    out['scores'][f.stem]=list(map(json.loads,f.read_text().splitlines()))
if p('decision.json').exists():out['decision']=json.loads(p('decision.json').read_text())
out['finished']=p('finished').exists()
print(json.dumps(out))
