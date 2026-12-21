from pathlib import Path as P
import collections,random,datetime,json,subprocess as sp,os,shutil,sys,tempfile
base=P(__file__).resolve().parent
models={'llama3.1:8b':'Llama 3.1 8B','mistral-nemo:12b':'Mistral NeMo 12B','gemma3:12b':'Gemma 3 12B'}
seeds=(42,43,44)
arms=('D0','G','E7','R','E6')
keys=sorted((base/'eval.txt').read_text().split())
assert len(set(keys))==len(keys)==37

def interval(deltas):
    rng=random.Random(42112)
    if len(set(deltas))==1:return '--'
    n=len(deltas)
    b=sorted(sum(rng.choices(deltas,k=n))*100/(3*n) for _ in range(10000))
    return '[%+.1f, %+.1f]'%(b[249],b[9749])

def report(data):
    lines=[r'\subsection{Paired component checks on the repair tasks}\label{sec:paired}',
    r'We revisited the same 17 HumanEval and 20 MBPP tasks after inspecting the original outcomes. We reused the seed 42 D0 and E6 workspaces and added seeds 43 and 44 at temperature zero. Repeated executions measure stability on these tasks. The 111 observations per model and policy represent 37 tasks. We call a run successful if it is accepted and passes the withheld suite.',
    r'P applies the changed-file and public-test rule to D0 without editing its code. R adds one repair on public failure to P. E6 adds a proposed assertion to the repair and acceptance process. G is the first direct generation before E7 can repair it. Both G and E7 require a changed module passing the public checks. E6 and E7 differ in both generation and verification. The paired contrasts below are exploratory and use task resampling, retaining all three runs per task. We report percentile intervals from 10,000 draws. A dash indicates no empirical variation. Intervals are marginal and are not adjusted for multiplicity.',
    r'\begin{table}[htbp]\centering\scriptsize\setlength{\tabcolsep}{4pt}\caption{Counts across three seeds per model. Unstable counts tasks with different accepted-pass outcomes across seeds. Tokens include input and output, in thousands.}\begin{tabular}{llrrrrr}\toprule Model & Policy & Accepted passes & Hidden passes & False accepts & Unstable & Tokens\\\midrule']
    comparisons=[]
    for m,name in models.items():
        byarm={}
        for arm in ('D0','P','R','E6','G','E7'):
            rows=[x for s in seeds for x in data['scores'][f'{s}-{m}-'+('D0' if arm=='P' else arm)]]
            accepted=lambda x: x['public_gate'] if arm=='P' else x['accepted']
            counts=collections.Counter(x['id'] for x in rows if accepted(x) and x['grade']==0)
            byarm[arm]=counts
            cells=[name,arm,str(sum(counts.values())),str(sum(x['grade']==0 for x in rows)),str(sum(bool(x['grade']) and accepted(x) for x in rows)),str(sum(0<counts[k]<3 for k in keys)),'%.1f'%(sum(x['input']+x['output'] for x in rows)/1000)]
            lines.append(' & '.join(cells)+r'\\')
        for a,b in [('P','D0'),('R','P'),('E6','R'),('E7','G'),('E7','E6')]:
            ds=[byarm[a][k]-byarm[b][k] for k in keys]
            comparisons.append(' & '.join([name,a+' minus '+b,'%+.1f'%(sum(ds)*100/111),interval(ds)])+r'\\')
    lines.extend([r'\bottomrule\end{tabular}\end{table}',r'\begin{table}[htbp]\centering\footnotesize\caption{Within-model changes in accepted passes, percentage points.}\begin{tabular}{llrr}\toprule Model & Contrast & Difference & 95\% interval\\\midrule',*comparisons,r'\bottomrule\end{tabular}\end{table}'])
    return '\n'.join(lines)+'\n'

def main():
    raw=sp.check_output(['ssh','-oBatchMode=yes','-oConnectTimeout=12','ubuntu-ts','cd agent_office_phong/paired && sha256sum -c --quiet manifest && python3 -'],input=(base/'snapshot.py').read_bytes(),timeout=90)
    d=json.loads(raw)
    archived=json.loads(P('replication/e6_replication.json').read_text())['scores']
    lines=[datetime.datetime.now().astimezone().isoformat(),d['service']]
    expected={f'{s}-{m}-{a}' for s in seeds for m in models for a in arms}
    bad=[]
    for key,v in sorted(d['scores'].items()):
        s,m,a=key.split('-')[0],key.split('-',1)[1].rsplit('-',1)[0],key.rsplit('-',1)[1]
        if key not in expected or collections.Counter(x['id'] for x in v)!=collections.Counter(keys) or any(x['error'] or x['calls']<1 or x['model']!=m or x['arm']!=a or x['grade'] not in (0,1,2) for x in v):
            bad.append(key)
        if s=='42' and a in ('D0','E6'):
            canonical=lambda rows:{(x['id'],x['digest'],x['grade'],x['accepted']) for x in rows}
            if canonical(v)!=canonical(archived[f'eval-{m}-{a}']):bad.append(key+' archive mismatch')
        lines.append(key+' graded=%d accepted_pass=%d false_accept=%d'%(len(v),sum(x['accepted'] and not x['grade'] for x in v),sum(x['accepted'] and bool(x['grade']) for x in v)))
    for key,n in d['progress'].items():
        if key not in d['scores']:lines.append(key+' workspaces=%d/37'%n)
    if bad:lines.append('REVIEW '+str(bad))
    if not d['finished'] and d['service']!='active':lines.append('Check paired-study logs')
    P('paired/status.txt').write_text('\n'.join(lines)+'\n')
    if not d['finished'] or bad:return
    assert set(d['scores'])==expected
    publish(d)
    P('paired/done').touch()
def publish(results):
    source=report(results)
    if P('paired_checks.tex').read_text()==source:return
    with tempfile.TemporaryDirectory(dir='.') as temp:
        d=P(temp)
        for p in [*P('.').glob('*.tex'),*map(P,['illustration','figures','replication','build_release.py','refs.bib','agreement.py','CHECKLIST-VI.md','human-review.zip','cover-letter.txt'])]:
            (shutil.copytree if p.is_dir() else shutil.copy)(p,d/p)
        (d/'paired_checks.tex').write_text(source)
        data=P('replication/paired_checks.json')
        (d/data).write_text(json.dumps(results,sort_keys=True,indent=1))
        env=dict(os.environ,TECTONIC=str(P('../../../../.texenv/bin/tectonic').resolve()))
        sp.run([sys.executable,'build_release.py'],cwd=d,env=env,check=True,timeout=240)
        for p in map(P,[data,'replication/SHA256SUMS.txt','paired_checks.tex','main.pdf','illustrated.pdf','replication.zip','overleaf.zip','harness-EMSE.zip']):
            (d/p).replace(p)

if __name__=="__main__":main()
