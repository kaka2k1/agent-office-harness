from evidence import evaluate
def test_evidence():
    def go(red,green,done=True):
        answers=iter([red,green])
        return evaluate('old','new','test',done,lambda *_:next(answers))['accepted']
    fail=(1,['1 failed'])
    ok=(0,['1 passed'])
    assert go(fail,ok)
    assert not go(fail,ok,False)
    for bad in [(5,[]),(2,['collection error']),(124,[]),(0,['1 skipped']),(1,[])]:
        assert not go(bad,ok)
        assert not go(fail,bad)
    assert not go(ok,ok)
    assert not go(fail,fail)
def test_no_change():
    assert not evaluate('x','x','test',True)['accepted']
    assert not evaluate('a','b','',True)['accepted']
def test_real_pytest():
    test='from solution import f\ndef test_f(): assert f()==3'
    assert evaluate('def f(): return 1','def f(): return 3',test,True)['accepted']

def test_paired_inference():
    from inference import estimates
    rows=[dict(id=i,arm=a,grade=0,accepted=a=='E5',tokens=1) for i in range(6) for a in ('D0','E5')]
    v=estimates(rows)
    assert v['p']==0.03125 and v['delta']==[100,0,0,-100]
    assert v['interval'] is None
    for r in rows:r['accepted']=False
    v=estimates(rows)
    assert v['p']==1 and v['w']==v['l']==0
