import json,sys
from pathlib import Path
from collections import Counter
models=['llama3.1:8b','mistral-nemo:12b','gemma3:12b']
def load(phase,m,arm):
    ids={json.loads(l)['id'] for l in open(phase+'.jsonl')}
    rows=list(map(json.loads,Path('grades',phase+'-'+m+'-'+arm+'.jsonl').read_text().splitlines()))
    assert Counter(r['id'] for r in rows)==Counter(ids)
    assert all(r['model']==m and r['arm']==arm and r['grade'] in (0,1,2,124) and r['calls']>0 for r in rows)
    return rows
def decide(arms):
    metrics={}
    for arm in arms:
        rows=[r for m in models for r in load('pilot',m,arm)]
        if any(r['error'] for r in rows):raise ValueError('Pilot infrastructure failure: review before selection')
        metrics[arm]=[sum(r['accepted'] and not r['grade'] for r in rows),
                      sum(r['accepted'] and bool(r['grade']) for r in rows),
                      sum(r['input']+r['output'] for r in rows)]
    eligible=[a for a in arms[1:] if metrics[a][0]>metrics['D0'][0] and metrics[a][1]<=metrics['D0'][1]]
    if not eligible and 'E8' not in arms:return 'extend'
    chosen=min(eligible or arms[1:],key=lambda a:(-metrics[a][0],*metrics[a][1:]))
    Path('decision.json').write_text(json.dumps(dict(arm=chosen,qualified=bool(eligible),metrics=metrics),indent=2))
    return chosen
if __name__=='__main__':
    if sys.argv[1]=='check':
        rows=load(*sys.argv[2:])
        print(*sys.argv[2:],len(rows),'errors',sum(bool(r['error']) for r in rows))
    else:print(decide(sys.argv[1:]))
