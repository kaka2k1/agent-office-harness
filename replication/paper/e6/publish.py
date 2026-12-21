from pathlib import Path as P
import datetime,sys,subprocess as sp,os,tempfile,shutil,json
from collections import Counter
base=P(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'e5'))
from inference import summarise
models={'llama3.1:8b':'Llama 3.1 8B','mistral-nemo:12b':'Mistral NeMo 12B','gemma3:12b':'Gemma 3 12B'}
def report(d):
    arm=d['decision']['arm']
    assert arm in ('E6','E7','E8')
    selected=d['decision']['qualified']
    lines=[r'\paragraph{Evaluation of the selected procedure.} We compared '+arm+' with D0 on 20 additional tasks per suite. We used the same reference checks as in the pilot, with each identifier disjoint from all previous function synthesis splits.']
    results={}
    for m in models:
        rows=[]
        for a in ('D0',arm):
            for r in d['scores']['eval-'+m+'-'+a]:
                rows.append(dict(r,arm='D0' if a=='D0' else 'E5',tokens=r['input']+r['output']))
        results[m]=rows
    reviewed=[r for r in results['llama3.1:8b'] if r.get('error')]
    if reviewed:
        v=[r for r in results['llama3.1:8b'] if r['id'].startswith('he') and r['id']!='he39']
        counts=[sum(x['accepted'] and not x['grade'] for x in v if x['arm']==a) for a in ('D0','E5')]
        lines.append('On HumanEval task 39 the Llama D0 run exhausted retries after HTTP 500 errors. We retained its unsuccessful attempt in the main comparison. Removing the entire pair leaves %d accepted passes for D0 and %d for E7 in 19 Llama HumanEval tasks.'%tuple(counts))
    stats=summarise(results)
    lines.extend([r'\begin{table}[htbp]\centering\scriptsize\setlength{\tabcolsep}{3pt}',
    r'\caption{Disjoint evaluation sets. Each pair shows D0 then '+arm+r' on 20 tasks. Columns give accepted passes, all hidden passes, false acceptances, missed passes, input plus output tokens in thousands, and paired wins and losses for '+arm+r'. Token totals include D0 when reused.}\begin{tabular}{llrrrrrr}\toprule Model & Suite & Accepted & Hidden & False & Missed & Tokens & W/L\\\midrule'])
    for (m,s),v in stats.items():
        counts=[]
        for a in ('D0','E5'):
            subset=[r for r in results[m] if r['arm']==a and r['id'].startswith(s)]
            assert len(subset)==20
            h=sum(not r['grade'] for r in subset)
            t=sum(r['accepted'] and not r['grade'] for r in subset)
            counts.append((t,h,sum(r['accepted'] for r in subset)-t,h-t))
        cells=['%d/%d'%pair for pair in zip(*counts)]
        cells+=['%.1f/%.1f'%tuple(x/1000 for x in v['tokens']),'%d/%d'%(v['w'],v['l'])]
        lines.append(' & '.join([models[m],{'he':'HumanEval','mb':'MBPP'}[s]]+cells)+r'\\')
    lines.append(r'\bottomrule\end{tabular}\end{table}')
    lines.append(r'\begin{table}[htbp]\centering\footnotesize\caption{Exploratory accepted-pass differences in percentage points. The intervals use 10,000 paired task bootstrap draws. A dash indicates zero empirical variance. Exact two-sided McNemar tests use Holm correction across the six contrasts.}\begin{tabular}{llrrr}\toprule Model & Suite & Difference & 95\% interval & Adjusted $p$\\\midrule')
    for (m,s),v in stats.items():
        ci=v['interval']
        cells=['%+.0f'%v['delta'][0],'[%+.0f, %+.0f]'%tuple(ci) if ci else '--','%.4g'%v['holm']]
        lines.append(' & '.join([models[m],{'he':'HumanEval','mb':'MBPP'}[s]]+cells)+r'\\')
    lines.append(r'\bottomrule\end{tabular}\end{table}')
    lines.append('The six contrasts reuse tasks across models. The small pilot, one seed and potential training exposure to public benchmarks limit generalisation. The comparison does not identify the independent effect of a repair step.')
    return '\n'.join(lines)+'\n'
def main():
    data=json.loads(sp.check_output(['ssh','-oBatchMode=yes','-oConnectTimeout=10','ubuntu-ts','cd agent_office_phong/e6 && sha256sum -c --quiet initial.lock study.lockfiles && python3 -'],input=(base/'snapshot.py').read_bytes(),timeout=60))
    lines=[datetime.datetime.now().astimezone().isoformat(),str(data['services'])]
    ids={s:set((base/(s+'.txt')).read_text().split()) for s in ('pilot','eval')}
    assert not ids['pilot']&ids['eval']
    bad=[]
    for key,n in sorted(data['running'].items()):
        phase,m,a=key.split('-',1)[0],key.split('-',1)[1].rsplit('-',1)[0],key.rsplit('-',1)[1]
        line=f'{key} {n}/{len(ids[phase])}'
        if key in data['scores']:
            v=data['scores'][key]
            def reviewed(r):
                return (key=='eval-llama3.1:8b-D0' and r['id']=='he39' and '(500)' in str(r['error']) and r['grade']==2 and not r['accepted'] and r['digest']=='e9cc86c3bb3b4e3bbf14a20c52a54c6d8f720edddc8a02a47aa26cce3b5d0cf3')
            if any(reviewed(r) for r in v):line+=' [reviewed HTTP 500 he39]'
            if Counter(r['id'] for r in v)!=Counter(ids[phase]) or any(r['arm']!=a or r['model']!=m or (r['error'] and not reviewed(r)) or r['calls']<1 or r['grade'] not in (0,1,2) for r in v):bad.append(key)
            line+=' graded accepted_pass=%d false_accept=%d'%(sum(r['accepted'] and not r['grade'] for r in v),sum(r['accepted'] and bool(r['grade']) for r in v))
        lines.append(line)
    if data['decision']:lines.append(str(data['decision']))
    if bad:lines.append('REVIEW '+str(bad))
    if not data['finished'] and data['services']['e6-study']!='active':lines.append('QUEUE STOPPED: review service logs')
    P('e6/status.txt').write_text('\n'.join(lines)+'\n')
    print(*lines,sep='\n')
    if not data['finished'] or bad:return
    assert set(data['scores'])==set(data['running'])
    for model in models:
        for a in ['D0',data['decision']['arm']]:
            assert len(data['scores'][f'eval-{model}-{a}'])==40
    publish(data)
    P('e6/done').touch()
def publish(results):
    source=report(results)
    if P('e6_results.tex').read_text()==source:return
    with tempfile.TemporaryDirectory(dir='.') as temp:
        d=P(temp)
        for p in [*P('.').glob('*.tex'),*map(P,['illustration','figures','replication','build_release.py','refs.bib','agreement.py','CHECKLIST-VI.md','human-review.zip','cover-letter.txt'])]:
            (shutil.copytree if p.is_dir() else shutil.copy)(p,d/p)
        (d/'e6_results.tex').write_text(source)
        data=P('replication/e6_results.json')
        (d/data).write_text(json.dumps(results,sort_keys=True,indent=1))
        env=dict(os.environ,TECTONIC=str(P('../../../../.texenv/bin/tectonic').resolve()))
        sp.run([sys.executable,'build_release.py'],cwd=d,env=env,check=True,timeout=240)
        for p in map(P,[data,'replication/SHA256SUMS.txt','e6_results.tex','main.pdf','illustrated.pdf','replication.zip','overleaf.zip','harness-EMSE.zip']):
            (d/p).replace(p)

if __name__=="__main__":main()
