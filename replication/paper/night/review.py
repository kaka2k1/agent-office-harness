import json,sys,time
from pathlib import Path as P
import strategies as s
def save(f,obj):
    tmp=f.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj))
    tmp.replace(f)
def review(t,model,root):
    k=t['id']
    for a in ['E7','E9','E10']:(root/a).mkdir(exist_ok=True)
    f=lambda a:root/a/(k+'.json')
    if f('E10').exists():return
    if not f('E7').exists():
        start=time.monotonic()
        rec=s.run(t,model,'E7',root)
        rec['wall_s']=time.monotonic()-start
        save(f('E7'),rec)
    old=json.loads(f('E7').read_text())
    start=time.monotonic()
    pub=t['seed']['test_spec.py']
    stub=t['seed']['solution.py']
    spec=t['title']+'\nStarter:\n'+stub+'\nPublic examples:\n'+pub
    test,tc=s.ask(model,'Return only a new boundary example as assert function_name(literal_arguments) == expected_literal. Do not repeat the provided input. No markdown.\n'+spec,160)
    probe=s.valid_assertion(test,stub,pub)
    testcode='from solution import *\ndef test_boundary():\n    '+(probe or 'pass')+'\n'
    def passed(code,tests):return s.execute(code,tests)[0]
    before=passed(old['code'],testcode) if probe else None
    prompt='Act as a Python reviewer. Return only the complete solution.py code with imports, no markdown. Correct failures, preserve the signature, and check edge cases. The suggested test can be wrong. Prioritize the specification. Do not special-case the examples.\n'+spec+'\nCandidate:\n'+old['code'][:6500]+'\nSuggested test: '+str(probe)+'\nTest passed: '+str(before)
    answer,rc=s.ask(model,prompt,2048)
    new=s.unfence(answer)
    improved=passed(new,pub) and new!=stub and (not probe or passed(new,testcode))
    use=improved and (not old['accepted'] or before is False)
    candidate=new if use else old['code']
    accept=improved if use else old['accepted']
    rec=dict(code=candidate,accepted=accept,probe=probe,probe_before=before,repaired=use,
             usage=old['usage']+[tc,rc],wall_s=old['wall_s']+time.monotonic()-start)
    save(f('E9'),rec)
    save(f('E10'),dict(rec,accepted=bool(accept and probe and (use or before))))
    print(model,k,'reviewed',flush=True)
if __name__=='__main__':
    for line in open('/app/tasks.jsonl'):review(json.loads(line),sys.argv[1],P('/out'))
