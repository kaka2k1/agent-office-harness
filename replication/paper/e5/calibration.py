import json
from evidence import evaluate
ids={json.loads(x)['id'] for x in open('pilot.jsonl')}
for k,seed,public,hidden,ref,spec in json.load(open('pool.json')):
    if k not in ids: continue
    for label,solution in [('reference',ref),('unchanged',seed),('cosmetic',seed+'\n# updated\n'),('syntax',seed+'\nif :\n')]:
        r=evaluate(seed,solution,public,True)
        assert r['accepted']==(label=='reference'),(k,label,r)
        print(k,label,r['reason'],flush=True)
