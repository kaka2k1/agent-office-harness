import json, datetime, os, tempfile, shutil, sys, subprocess as sp
from pathlib import Path as P
base=P(__file__).resolve().parent
sys.path.insert(0,str(base))
from choose import models,summary,select
names=['Llama 3.1 8B','Mistral NeMo 12B','Gemma 3 12B']
def report(d):
    arm=d['decision']['arm']
    intro='The selected strategy met the pilot rule.' if d['decision']['qualified'] else 'Neither strategy qualified. The comparison is diagnostic.'
    lines=[r'\subsection{Reviewing direct synthesis on additional MBPP tasks}',
    'We excluded all 133 task identifiers used in earlier synthesis experiments. We used 12 additional eligible sanitised MBPP tasks for selection and 40 further tasks for evaluation. E9 asked the same model for a boundary assertion without showing the candidate. A separate call reviewed the E7 module. We used the revision only after a failed public or boundary check and only if the revision passed the public tests and any usable boundary check. E10 also withheld acceptance without a passing boundary assertion.',
    'We required at least as many accepted passes and no more false acceptances than E7 on the pilot, with a strict improvement on one measure. We ranked alternatives by accepted passes, fewer false acceptances and fewer tokens, in that order. '+intro+' We compared '+arm+' with E7 on identical tasks and counted review costs. This analysis is exploratory.',
    r'\begin{table}[htbp]\centering\footnotesize\caption{Additional MBPP outcomes per 40 tasks. Pairs give E7 then '+arm+r'. Token totals include input and output, in thousands.}\begin{tabular}{lrrrrr}\toprule Model & Accepted passes & Hidden passes & False accepts & Tokens & Wins/losses\\\midrule']
    for m,name in zip(models,names):
        v=[d['scores']['eval-'+m+'-'+a] for a in ('E7',arm)]
        totals=[summary(x) for x in v]
        good=[{r['id'] for r in x if r['accepted'] and not r['grade']} for x in v]
        cells=[name,'%d/%d'%tuple(t[0] for t in totals),'%d/%d'%tuple(sum(not r['grade'] for r in x) for x in v),'%d/%d'%tuple(t[1] for t in totals),'%.1f/%.1f'%tuple(t[2]/1000 for t in totals),'%d/%d'%(len(good[1]-good[0]),len(good[0]-good[1]))]
        lines.append(' & '.join(cells)+r'\\')
    return '\n'.join(lines+[r'\bottomrule\end{tabular}\end{table}'])+'\n'
def main():
    d=json.loads(sp.check_output(['ssh','-oBatchMode=yes','-oConnectTimeout=12','ubuntu-ts','cd agent_office_phong/overnight-e9 && sha256sum -c --quiet manifest && python3 -'],input=(base/'snapshot.py').read_bytes(),timeout=60))
    lines=[datetime.datetime.now().astimezone().isoformat()]
    lines.extend(k+' '+d[k] for k in ('e6-rep','e9-watch.timer','e9-overnight'))
    lines.extend(f'{k} {n}/'+('12' if k.startswith('pilot-') else '40') for k,n in sorted(d['running'].items()))
    if d['decision']:lines.append(str(d['decision']))
    valid=True
    for phase in ('pilot','eval'):
        ids=set((base/(phase+'.txt')).read_text().split())
        assert len(ids)==(12 if phase=='pilot' else 40)
        arms=['E7','E9','E10'] if phase=='pilot' else ['E7',d['decision']['arm']] if d['decision'] else []
        for m in models:
            for a in arms:
                key=phase+'-'+m+'-'+a
                v=d['scores'].get(key,[])
                if not v:
                    valid=False
                    continue
                ok=len(v)==len(ids) and {x['id'] for x in v}==ids and all(x['model']==m and x['arm']==a and x['grade'] in (0,1,2) and (not x['accepted'] or x['public']==0 and x['changed']) and x['calls']>0 for x in v)
                valid &= ok
                lines.append(key+' accepted_pass=%d false_accept=%d tokens=%d'%tuple(summary(v))+('' if ok else ' REVIEW'))
    if d['finished'] and not valid:lines.append('REVIEW before publication')
    P('overnight/status.txt').write_text('\n'.join(lines)+'\n')
    if not d['finished'] or not valid:return
    metrics={a:summary([r for m in models for r in d['scores']['pilot-'+m+'-'+a]]) for a in ('E7','E9','E10')}
    assert metrics==d['decision']['pilot'] and select(metrics)==(d['decision']['arm'],d['decision']['qualified'])
    if not P('e6/rep-done').exists():return
    publish(d)
    P('overnight/done').touch()
def publish(results):
    source=report(results)
    if P('night_review.tex').read_text()==source:return
    with tempfile.TemporaryDirectory(dir='.') as temp:
        d=P(temp)
        for p in [*P('.').glob('*.tex'),*map(P,['illustration','figures','replication','build_release.py','refs.bib','agreement.py','CHECKLIST-VI.md','human-review.zip','cover-letter.txt'])]:
            (shutil.copytree if p.is_dir() else shutil.copy)(p,d/p)
        (d/'night_review.tex').write_text(source)
        data=P('replication/night_review.json')
        (d/data).write_text(json.dumps(results,sort_keys=True,indent=1))
        env=dict(os.environ,TECTONIC=str(P('../../../../.texenv/bin/tectonic').resolve()))
        sp.run([sys.executable,'build_release.py'],cwd=d,env=env,check=True,timeout=240)
        for p in map(P,[data,'replication/SHA256SUMS.txt','night_review.tex','main.pdf','illustrated.pdf','replication.zip','overleaf.zip','harness-EMSE.zip']):
            (d/p).replace(p)

if __name__=="__main__":main()
