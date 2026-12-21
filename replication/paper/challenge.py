"""Post-hoc boundary probes. Each line is one task's conjunctive test."""
import base64, datetime, importlib, sys, ipaddress, itertools
from datetime import date
def invalid(f,*args):
    try:f(*args)
    except ValueError:return
    raise AssertionError('expected ValueError')
def check(name,m):
    if name=='pettycash':
        p=m.PettyCash(55000);p.spend(50000,'x');p.spend(2000,'y',receipt=False);assert p.cash_on_hand()==3000
    elif name=='coa':
        assert m.parse_code('0.9999.0')==(0,9999,0);invalid(m.parse_code,'1.00')
    elif name=='assettag':
        assert m.format_tag('ZX','BOX',99999)=='ZX-BOX-99999';invalid(m.format_tag,'ZX','BOX',100000)
    elif name=='service':
        assert m.add_months(date(2096,2,29),48)==date(2100,2,28)
    elif name=='headcount':
        e=[dict(emp='u',type='hire',dept='x',date='2024-02-28'),dict(emp='u',type='term',date='2024-02-29')]
        assert [m.headcount(e,d) for d in ['2024-02-29','2024-03-01']]==[1,0]
    elif name=='budgetctl':
        b=m.Budget({'Z':99}); b.commit('Z',99,'r'); assert b.available('Z')==0;b.cancel('r');assert b.available('Z')==99
    elif name=='reqpo':
        invalid(m.consolidate,[dict(id='1',dept='A',vendor='V',sku='g',qty=1,unit_price=1,need_by='2100-02-29')])
    elif name=='benefits':
        assert m.eligibility_date(date(2023,8,31),'retirement')==date(2024,2,29)
    elif name=='contracts':
        assert m.term_end(date(2099,12,31),2)==date(2100,2,27)
    elif name=='poamend':
        p=m.PurchaseOrder([('p',7,3),('q',1,0)]);p.approve();p.receive(1,7);assert p.open_value()==0
    elif name=='ipv6':
        for s in ['0:0:1:2:3:0:0:5','1:2:3:4:5:6:7:0','::','a::1']:
            assert m.compress(s)==ipaddress.IPv6Address(s).compressed
    elif name=='base32codec':
        for n in range(17):
            data=bytes(range(n)); ref=base64.b32encode(data).decode()
            assert m.b32encode(data)==ref and m.b32decode(ref)==data
    elif name=='hexdump':
        for n in (1,7,15,16,17,33):
            s=bytes(range(25,25+n));assert m.parse_hexdump(m.hexdump(s,start=127))==s
    elif name=='tlv':
        invalid(m.decode,bytes([1,128])+bytes(128))
    elif name=='heartbeat':
        h=m.HeartbeatMonitor(7,3);h.register('X',0);assert h.status('X',21)=='offline'
    elif name=='battery':
        b=m.Battery(200,50,0.5);assert b.apply(0,999)==50 and b.apply(-100,3600)==75
    elif name=='httphead':
        invalid(m.parse_head,'GET / HTTP/1.1\r\n: x\r\n\r\n')
    elif name=='urlresolve':
        assert m.resolve('http://e/a/b/c?q=1','../../d#z')=='http://e/d#z'
    elif name=='loglevels':
        assert m.effective_level('a.bc.d',1,{'a.b':4,'a':2,'a.bc':3})==3
    elif name=='clockoffset':
        assert m.offset_delay(100,96,97,105)==(-6,4)
    elif name=='blackjack':
        assert m.hand_value(['A','A','9'])==21 and m.hand_value(['A','A','10'])==12
    elif name=='attendance':
        assert m.rate([dict(student='b',date='2024-02-29',status=s) for s in ['A','P','L','A']],'b')==0
    elif name=='waitlist':
        assert m.Section(0).seats_free()==0
    elif name=='clinicq':
        c=m.ClinicQueue(max_urgent_streak=1);c.take_ticket('B');c.take_ticket('A',True);c.take_ticket('C',True);assert [c.call_next()['name'] for i in range(3)]==['A','B','C']
    elif name=='catalog':
        assert m.can_enroll({'a':dict(credits=1),'b':dict(credits=2,prereqs=['a'])},{'a'},'b')
    elif name=='yacht':
        assert m.score('chance',[1,2,2,2,6],wild=2)==25
    elif name=='leitner':
        d=m.Deck();d.add('x',17);assert d.due_cards(16)==[] and d.due_cards(17)==['x']
    elif name=='quiz':
        assert m.score_question(dict(id='x',type='multi',correct=['a','b'],points=7),['b','b','a'])==7
    elif name=='timetable':
        for i in range(0,1440,17):assert m.to_min(m.to_hhmm(i))==i
    elif name=='vaxsched':
        assert m.status({'name':'X','doses':[{'min_age':7,'max_age':7}]},'2024-02-22',[],'2024-02-29')=='due'
    elif name=='hull':
        assert m.is_inside_hull([(7,1),(7,9)],(7,9)) and not m.is_inside_hull([(7,1),(7,9)],(7,10))
    elif name=='rle':
        for s in ['01','a1a','\\1','a'*103,'12\\'*5]:assert m.decode(m.encode(s))==s
        invalid(m.decode,'01b')
    elif name=='accountmerge':
        u=m.UnionFind();assert u.union(0,'x') and u.union('x',-2) and u.find(0)==u.find(-2) and not u.union(-2,0)
    elif name=='anagrams':
        assert m.normalize('Åb 19!')=='19ab'
    elif name=='argsplit':
        v=['','a b','"',"'",'a\\','b\tc'];assert m.split_args(m.join_args(v))==v
    elif name=='sparse':
        a=m.SparseMatrix(1,2,{(0,1):-7});a.set(0,1,0);assert a.to_dense()==[[0,0]]
    elif name=='mstforest':
        assert not m.is_unique_mst([1,2,3],[(1,2,1),(2,3,1),(1,3,1)])
    elif name=='rrsched':
        assert m.simulate_rr([('x',5,3),('y',7,1)],2)['finish']=={'x':9,'y':8}
    elif name=='rectunion':
        rects=[(0,0,3,2),(1,1,4,3),(3,0,4,1)]
        assert m.union_area(rects)==11 and m.max_overlap_depth(rects)==2
    elif name=='substr':
        assert m.find_all('aaaaaa','aaa')==[0,1,2,3] and m.count_non_overlapping('aaaaaa','aaa')==2
    else:raise KeyError(name)
if __name__=='__main__':
    sys.path.insert(0,'.')
    check(sys.argv[1],importlib.import_module(sys.argv[1]))
    print('PROBE_OK')
