import strategies as s
stub='def f(x):\n    raise NotImplementedError\n'
public='from solution import f\ndef test_x():assert f(1)==2\n'
yes='def f(x):return x+1'
assert s.execute(yes,public)[0]
assert not s.execute(stub,public)[0]
assert not s.execute(yes,'')[0]
assert s.valid_assertion("assert f(2)==3",stub,public)
for x in ["assert f(1)==2","assert f(x)==2","assert 1==1","assert g(2)==3","assert f(2)==3\nx=1"]:
    assert not s.valid_assertion(x,stub,public)
print('checks passed')
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
task=dict(id='t',title='Return x+1',seed={'solution.py':stub,'test_spec.py':public})
def attempt(arm,code,answers):
    with TemporaryDirectory() as d:
        f=Path(d,'work/D0/t/solution.py')
        f.parent.mkdir(parents=True)
        f.write_text(code)
        with patch.object(s,'ask',side_effect=[(x,[9,4]) for x in answers]):
            return s.run(task,'test',arm,Path(d))
assert attempt('E6',stub,['assert f(3)==4',yes])['accepted']
assert not attempt('E6',yes,['assert f(3)==5',stub])['accepted']
assert attempt('E6',yes,['assert f(3)==5',stub])['code']==yes
assert attempt('E7',stub,[stub,yes])['accepted']
assert attempt('E8',yes,['assert f(3)==4',yes])['accepted']
assert not attempt('E8','def f(x):return 2',['assert f(3)==4',yes])['accepted']
print('repair and selection fixtures passed')
