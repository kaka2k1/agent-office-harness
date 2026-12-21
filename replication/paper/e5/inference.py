"""Task-paired exploratory estimates. Use with replication/e5_results.json."""

import json, math, random, sys

def estimates(rows):
    by_key={(r['id'],r['arm']):r for r in rows}
    tasks=sorted({k for k,a in by_key})
    assert len(rows)==len(by_key)==2*len(tasks) and tasks
    def vector(r):
        ok=r['grade']==0
        return (int(ok and r['accepted']),int(ok),int(not ok and r['accepted']),int(ok and not r['accepted']))
    diffs=[]
    for task in tasks:
        d,e=[vector(by_key[task,a]) for a in ('D0','E5')]
        diffs.append([y-x for x,y in zip(d,e)])
    rng=random.Random(20261220)
    n=len(tasks)
    delta=[r[0] for r in diffs]
    w,l=delta.count(1),delta.count(-1)
    exact=min(1,2*sum(math.comb(w+l,i) for i in range(min(w,l)+1))/2**(w+l))
    samples=sorted(100*sum(rng.choices(delta,k=n))/n for _ in range(10000))
    return dict(n=n,w=w,l=l,delta=[100*sum(x)/n for x in zip(*diffs)],
                interval=[samples[249],samples[9749]] if len(set(delta))>1 else None,
                p=exact,tokens=[sum(r['tokens'] for r in rows if r['arm']==a) for a in ('D0','E5')],
                collection_errors=[sum(r['grade']==2 for r in rows if r['arm']==a) for a in ('D0','E5')])

def summarise(results):
    stats={(model,suite):estimates([r for r in rows if r['id'].startswith(suite)])
           for model,rows in results.items() for suite in ('he','mb')}
    # Reserve all six comparisons even when only a subset has completed.
    running=0.
    for i,v in enumerate(sorted(stats.values(),key=lambda x:x['p'])):
        running=max(running,min(1.,(6-i)*v['p']))
        v['holm']=running
    return stats

if __name__=='__main__':
    for k,v in summarise(json.load(open(sys.argv[1]))['models']).items():
        print(k,v)
