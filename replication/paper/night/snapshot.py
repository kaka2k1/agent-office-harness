from pathlib import Path as P
import json,subprocess
s={'scores':{},'running':{},'finished':P('finished').exists(),'decision':None}
for key in ('e6-rep','e9-watch.timer','e9-overnight'):
    s[key]=subprocess.getoutput('systemctl --user is-active '+key)
for f in P('grades').glob('*.jsonl'):s['scores'][f.stem]=list(map(json.loads,f.read_text().splitlines()))
for d in P('out').glob('*'):
    if d.is_dir():s['running'][d.name]=len(list((d/'E10').glob('*.json')))
if P('decision.json').exists():s['decision']=json.loads(P('decision.json').read_text())
print(json.dumps(s))
