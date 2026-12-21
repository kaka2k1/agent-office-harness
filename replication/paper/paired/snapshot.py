from pathlib import Path
import json,subprocess
d=dict(scores={},finished=Path('finished').exists(),progress={},
       service=subprocess.getoutput('systemctl --user is-active paired-study'))
for p in Path('grades').glob('*.jsonl'):
    d['scores'][p.stem]=list(map(json.loads,p.read_text().splitlines()))
for p in Path('out').iterdir():
    f=p/'results.json'
    if f.exists():d['progress'][p.name+'-D0']=len(json.loads(f.read_text())['rows'])
    for a in ('E7','R','E6'):
        if (p/a).is_dir():d['progress'][p.name+'-'+a]=len(list((p/a).glob('*.json')))
print(json.dumps(d))
