"""Public-only candidate generation. Run exclusively in the disposable Docker job."""
import ast, json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

def ask(model,prompt,limit):
    body=dict(model=model,prompt=prompt,stream=False,
              options=dict(temperature=0,seed=int(os.environ["AO_CLI_SEED"]),num_ctx=16384,num_predict=limit))
    req=urllib.request.Request('http://127.0.0.1:21680/api/generate',
        data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req,timeout=240) as response:
                reply=json.load(response)
            return reply['response'].strip(),[reply.get('prompt_eval_count',0),reply.get('eval_count',0)]
        except (OSError,ValueError,KeyError):
            if attempt==2:raise
            time.sleep(3)

def unfence(s):
    if '~~~' in s:s=s.replace('~~~',chr(96)*3)
    if chr(96)*3 in s:
        s=s.split(chr(96)*3)[1].strip()
        if s.split('\n',1)[0].lower() in ('python','py','python3'):
            s=s.partition('\n')[2]
    return s.strip()+'\n'

def valid_assertion(text,stub,public):
    try:
        fn=next(f.name for f in ast.parse(stub).body if isinstance(f,ast.FunctionDef))
        stmt,=ast.parse(unfence(text)).body
        if not isinstance(stmt,ast.Assert) or stmt.msg:return None
        expr=stmt.test
        if not isinstance(expr,ast.Compare) or len(expr.ops)!=1 or not isinstance(expr.ops[0],ast.Eq):return None
        c=expr.left
        if not isinstance(c,ast.Call) or not isinstance(c.func,ast.Name) or c.func.id!=fn or c.keywords:return None
        for a in [*c.args,expr.comparators[0]]:ast.literal_eval(a)
        if ast.unparse(c).replace(' ','') in (stub+public).replace(' ',''):return None
        return ast.unparse(stmt)
    except (ValueError,TypeError,SyntaxError,StopIteration,RecursionError):return None

def execute(code,test,other=None):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        (p/'solution.py').write_text(code)
        (p/'test_spec.py').write_text(test)
        if other is not None:(p/'second.py').write_text(other)
        try:
            proc=subprocess.run(['python3','-m','pytest','-q','--tb=short','-p','no:cacheprovider','test_spec.py'],
                env={'PATH':'/usr/bin:/bin','HOME':tmp,'PYTEST_DISABLE_PLUGIN_AUTOLOAD':'1'},cwd=tmp,capture_output=True,timeout=8)
            out=proc.stdout.decode(errors='replace')[-1300:]
            return proc.returncode==0 and 'passed' in (out.strip().splitlines() or [''])[-1],out
        except subprocess.TimeoutExpired:return False,'timeout'

def run(task,model,arm,root):
    k=task['id']
    base=(root/'work'/'D0'/k/'solution.py')
    if base.is_symlink():raise RuntimeError('linked output')
    start=base.read_text(errors='replace') if base.is_file() else ''
    stub=task['seed']['solution.py']
    public=task['seed']['test_spec.py']
    spec=task['title']+'\nStarter:\n'+stub+'\nPublic examples:\n'+public
    calls=[]
    def generate(prompt,limit=2048):
        answer,usage=ask(model,prompt,limit)
        calls.append(usage)
        return unfence(answer)
    solve='Return only a complete Python solution.py module with imports. No markdown or tests. Match the requested function signature and all edge cases.\n'+spec
    probe=None
    if arm in ('E6','E8'):
        probe=valid_assertion(generate('Give exactly one Python assert statement of form assert function_name(literal_arguments) == expected_literal for a NEW simple boundary example implied by this task. No comments or markdown. Use literal inputs only.\n'+spec,160),stub,public)
    test='from solution import *\ndef test_boundary():\n    '+(probe or 'pass')+'\n'
    code=start if arm in ('E6','R') else generate(solve)
    initial=code
    passed,diag=execute(code,public)
    first_pass=passed
    probe_ok=None
    if arm=='E6' and probe and passed:
        probe_ok,diag=execute(code,test)
    repaired=False
    if not passed or probe_ok is False:
        reason=('Speculative example, check its validity before changing code:\n'+test if passed else 'Public test failed.')
        revised=generate(solve+'\nRepair this attempt:\n'+code[:5500]+'\n'+reason+'\n'+diag)
        good,_=execute(revised,public)
        if good and (not passed or execute(revised,test)[0]):
            code=revised
            passed=True
            repaired=True
    if arm=='E6' and passed and probe:probe_ok=execute(code,test)[0]
    if arm=='E8':
        probe_ok=False
        if probe and passed and execute(start,public)[0]:
            call=ast.unparse(ast.parse(probe).body[0].test.left)
            compare='import solution, second\ndef test_agree():\n    assert solution.'+call+' == second.'+call+'\n'
            probe_ok=execute(code,compare,start)[0]
    return dict(initial=initial,first_pass=first_pass,code=code,changed=code!=stub,accepted=passed and code!=stub and probe_ok is not False,
                public=passed,probe=probe,probe_ok=probe_ok,repaired=repaired,usage=calls)

if __name__=='__main__':
    model,arm=sys.argv[1:]
    root=Path('/out')
    dest=root/arm
    dest.mkdir(exist_ok=True)
    for line in open('/app/tasks.jsonl'):
        task=json.loads(line)
        f=dest/(task['id']+'.json')
        if f.exists():continue
        t=time.monotonic()
        rec=run(task,model,arm,root)
        rec['wall_s']=time.monotonic()-t
        tmp=f.with_suffix('.tmp')
        tmp.write_text(json.dumps(rec))
        tmp.replace(f)
        print(model,arm,task['id'],rec['public'],rec['accepted'],flush=True)
