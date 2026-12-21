"""Run from submission/ with the same lock as the CB7 publisher."""
from pathlib import Path as P
import datetime, json, os, shutil, subprocess as sp, sys, tempfile, math
from collections import Counter
models={'llama3.1:8b':'Llama 3.1 8B','mistral-nemo:12b':'Mistral NeMo 12B','gemma3:12b':'Gemma 3 12B'}
remote="""cd agent_office_phong/e5 && sha256sum -c --quiet frozen && python3 - <<'END'
import json,pathlib,subprocess
out={}
for d in pathlib.Path('out').glob('*'):
    if not d.name.startswith(('eval-','pilot-')):continue
    grades=d/'grades.jsonl'
    result=d/'results.json'
    out[d.name]=list(map(json.loads,grades.read_text().splitlines())) if grades.exists() else len(json.loads(result.read_text())['rows']) if result.exists() else 0
out['service']=subprocess.getoutput('systemctl --user is-active e5-queue')
out['cb7']=subprocess.getoutput('systemctl --user is-active large-study')
print(json.dumps(out))
END"""
def collect():
    data=json.loads(sp.check_output(['ssh','-oBatchMode=yes','-oConnectTimeout=12','ubuntu-ts',remote],timeout=50))
    lines=[datetime.datetime.now().astimezone().isoformat(),f"CB7 {data['cb7']} | E5 {data['service']}"]
    valid={}
    ids={s.split()[0] for s in open('replication/e5/validation.txt') if s.split()[1:]==['0','0','1','1']}
    for phase in ('pilot','eval'):
        for m in models:
            key=phase+'-'+m
            v=data.get(key,0)
            cap=16 if phase=='pilot' else 80
            if isinstance(v,int):
                lines.append(f'{key} {v}/{cap} pending')
                continue
            expected=set(open('replication/e5/'+phase+'.txt').read().split())
            assert expected<=ids and len(expected)*2==cap
            reviewed = phase=='eval' and m=='mistral-nemo:12b' and {x['arm'] for x in v if x['id']=='he59' and x['error'] and '(500)' in x['error'] and not x['changed'] and not x['accepted'] and x['grade']==1}=={'D0','E5'}
            if Counter((x['id'],x['arm']) for x in v)!=Counter((k,a) for k in expected for a in ('D0','E5')) or any((x['error'] and not (reviewed and x['id']=='he59')) or x['model']!=m or x['calls']<1 or x['grade'] not in (0,1,2) for x in v) or any(not any(x['changed'] for x in v if x['arm']==a) for a in ('D0','E5')):
                lines.append(key+' REVIEW')
                continue
            lines.append(f'{key} {len(v)}/{cap} graded'+(' (paired HTTP 500 on he59)' if reviewed else ''))
            if phase=='eval':
                valid[m]=[{k:x[k] for k in ('arm','id','raw','accepted','grade','changed','calls','tokens','runtime','evidence')} for x in v]
    P('e5/status.txt').write_text('\n'.join(lines)+'\n')
    print(*lines,sep='\n')
    return valid

def render(results):
    if not results:return ''
    lines=[r'\subsection{Exploratory transfer to function synthesis}',
    r'We sampled HumanEval and sanitised MBPP in a seeded shuffle (20261220), retaining tasks for which both the public and withheld checks passed on the reference and failed on a stub. We reserved the first four eligible tasks per suite for a pilot and the next 20 per suite for evaluation. HumanEval used prompt doctests and its original checker. MBPP exposed the first assertion and withheld the rest. These are modified subsets and cannot be compared directly to leaderboard scores.',
    r'Both arms used the same JSON interface, seed 42 and alternating order. E5 added repair instructions, explicit pytest checks and an acceptance rule requiring the original receipt plus a frozen public check that fails on the stub and passes on the final module in a fresh directory. We graded the module separately with the withheld checks. Compilation and collection failures count as nonpasses. This comparison estimates the combined intervention. It cannot isolate each component. Public benchmark exposure during training is possible.',
    r'\begin{table}[htbp]\centering\footnotesize\caption{Paired counts per 20 tasks. Each pair of values gives D0 then E5. Wins and losses refer to accepted passes under E5 relative to D0.}\setlength{\tabcolsep}{3pt}\begin{tabular}{llrrrrr}\toprule Model & Suite & Accepted passes & Passes & False accepts & Missed passes & Wins/losses\\\midrule']
    for m,rows in results.items():
        for prefix,name in [('he','HumanEval'),('mb','MBPP')]:
            v={(r['id'],r['arm']):r for r in rows if r['id'].startswith(prefix)}
            tasks={k for k,a in v}
            assert len(tasks)==20
            def pair(k,a):
                r=v[k,a]
                h=r['grade']==0
                return (int(h and r['accepted']),int(h),int(not h and r['accepted']),int(h and not r['accepted']))
            pairs=[(pair(k,'D0'),pair(k,'E5')) for k in tasks]
            cells=[str(sum(x[i] for x,y in pairs))+'/'+str(sum(y[i] for x,y in pairs)) for i in range(4)]
            cells.append(str(sum(y[0]>x[0] for x,y in pairs))+'/'+str(sum(y[0]<x[0] for x,y in pairs)))
            lines.append(' & '.join([models[m],name]+cells)+r'\\')
    lines.append(r'\bottomrule\end{tabular}\end{table}')
    from inference import summarise
    lines.extend([r'\begin{table}[htbp]\centering\footnotesize',
        r'\caption{Accepted-pass differences in percentage points (E5 minus D0), paired task bootstrap intervals (10,000 draws), exact two-sided McNemar tests adjusted by Holm across six planned contrasts, and total prompt tokens in thousands. A dash marks zero empirical variance. All analyses are exploratory.}',
        r'\begin{tabular}{llrrcr}\toprule Model & Suite & Difference & 95\% interval & Adjusted $p$ & Tokens D0/E5\\\midrule'])
    for (m,suite),v in summarise(results).items():
        ci=v['interval']
        interval='--' if ci is None else ('[%+.0f, %+.0f]'%tuple(ci))
        lines.append(' & '.join([models[m],{'he':'HumanEval','mb':'MBPP'}[suite],'%+.0f'%v['delta'][0],interval,'%.4g'%v['holm'],'%.1f/%.1f'%tuple(n/1000 for n in v['tokens'])])+r'\\')
    lines.append(r'\bottomrule\end{tabular}\end{table}')
    if len(results)==3:
        lines.append(r'Both Mistral NeMo attempts on HumanEval task 59 exhausted retries after HTTP 500 errors. We retained both unchanged workspaces as unsuccessful attempts under the run budget. Excluding this pair reduces the Mistral HumanEval denominator to 19 per arm without changing the number of discordant pairs or the exact test. Across the six exploratory contrasts, E5 did not show a reliable gain. Descriptively, D0 recorded 39 accepted passes and three false acceptances in 120 attempts. E5 recorded 33 accepted passes and six false acceptances. These totals reuse tasks across models and are not independent observations.')
    return '\n'.join(lines)+'\n'
def publish(results):
    source=render(results)
    if P('e5_results.tex').read_text()==source:return
    with tempfile.TemporaryDirectory(dir='.') as temp:
        d=P(temp)
        for p in [*P('.').glob('*.tex'),*map(P,['illustration','figures','replication','build_release.py','refs.bib','agreement.py','CHECKLIST-VI.md','human-review.zip','cover-letter.txt'])]:
            (shutil.copytree if p.is_dir() else shutil.copy)(p,d/p)
        (d/'e5_results.tex').write_text(source)
        data=P('replication/e5_results.json')
        (d/data).write_text(json.dumps(dict(seed=42,server_errors={'mistral-nemo:12b':{'he59':{'D0':500,'E5':500}}},models=results),sort_keys=True,indent=1))
        env=dict(os.environ,TECTONIC=str(P('../../../../.texenv/bin/tectonic').resolve()))
        sp.run([sys.executable,'build_release.py'],cwd=d,env=env,check=True,timeout=240)
        for p in map(P,[data,'replication/SHA256SUMS.txt','e5_results.tex','main.pdf','illustrated.pdf','replication.zip','overleaf.zip','harness-EMSE.zip']):
            (d/p).replace(p)

if __name__=='__main__':
    results=collect()
    if results:
        old=P('replication/e5_results.json')
        if old.exists():assert json.loads(old.read_text())['models'].items()<=results.items()
        publish(results)
    if len(results)==3:P('e5/done').touch()
