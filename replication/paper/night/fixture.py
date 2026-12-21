import review,strategies,json,choose
from pathlib import Path
task=dict(id='demo',title='increment',seed={'solution.py':'def inc(x):\n    raise NotImplementedError\n','test_spec.py':'from solution import inc\ndef test_inc():assert inc(1)==2\n'})
answers=iter(['def inc(x):return 2','assert inc(3)==4','def inc(x):return x+1'])
strategies.ask=lambda *args:(next(answers),[10,20])
review.review(task,'demo',Path('/out'))
assert 'x+1' in json.load(open('/out/E9/demo.json'))['code']
assert json.load(open('/out/E10/demo.json'))['accepted']
assert choose.select({'E7':[3,2,1],'E9':[4,3,9],'E10':[3,1,9]})==('E10',True)
assert not choose.select({'E7':[3,2,1],'E9':[4,3,9],'E10':[2,1,9]})[1]
print('PASS')
