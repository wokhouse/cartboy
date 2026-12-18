"""Detached source with receiver pull intact, both outputs commanded high. Units us.
The control has one driver; identify the affected nets by terminal, not a fixed low mask.
"""
from timed import Device,decode,D
from renewal import first
import csv,itertools,hashlib,sys,collections
assert __debug__
old=D/'control/board-1o.json';current=D/'board.json'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='1e0fd2063c5195d0b62098ac52f185f1c4190b71af4a05e49b8eec1c5726ef51'
rows=[]
def test(path,label):
    p=decode(path)[0];pins=(p['U20'][13],p['U23'][13]);sources={k:n for k,n in p['U1'].items() if n in pins}
    assert set(sources.values())==set(pins) and len(sources)==len(set(pins))
    assert p['U1'][20]=='DRAW_SENSE' and p['U1'][21]=='OK_SENSE'
    assert p['U8'][1]==p['TP11'][1]=='STOP_A' and p['U6'][1]==p['TP12'][1]=='STOP_B'
    for net in pins:
        assert sum(r.startswith('R') and v=={1:net,2:'GND'} for r,v in p.items())==1
    cases=[('intact',{},'A'),('intentional',{},'-')]
    cases.extend((f'U1.{pin}',{net:0},'A')for pin,net in sources.items())
    cases.extend([('both low',{net:0 for net in pins},'A'), ('U20.11 + B low',{'RUN_A':0,pins[1]:0},'A'), ('U23.11 + A low',{'RUN_B':0,pins[0]:0},'A')])
    for (tag,fault,cmd),timers,interval,restore,grant in itertools.product(cases,[(12000,12000),(12000,28000),(28000,12000),(28000,28000)],(6000,11999,12000,27999,28000,40000),(0,1),('absent','held','new')):
        d=Device(path,timers);k='K' if grant=='held' else ''
        assert [d.drive(s+(k if i>3 else ''),t)for i,(s,t)in enumerate(first)]==['00']*5+['11','00']
        d.trace.clear();d.force=fault;assert d.drive(cmd+k,interval)=='00'
        def pair(names):return ''.join(str(d.v[z])for z in names)
        raw=pair(pins);seen=[pair([a+'_'+c for c in 'AB'])for a in ('RUN','WAIT','DONE','CREDIT','READY','FRESH','GUARD')]
        if restore:d.force={}
        assert d.drive('A'+k,1000)=='00'
        if grant=='new':assert d.drive('AK',1000)==d.drive('A',1000)=='00'
        y=d.drive('AD'+k,1000);assert all(item[1]=='00' for item in d.trace[:-1]); monitor=pair(['BOTH_DRAW','BOTH_OK']);assert monitor=='11'
        rows.append([label,tag,*timers,interval,restore,grant,raw,*seen,monitor,y])
        if tag in ('intentional','intact','both low'):
            assert y==('11'if grant=='new' and interval>=max(timers) and (tag=='intentional' or tag=='both low' and restore) else '00')
    sel=[r for r in rows if r[0]==label];opens=[r for r in sel if r[1].startswith('U1.')]
    print(label,'contact -> nets',sources,'outputs after one open',collections.Counter(r[-1] for r in opens))
    for r in sel:
        if r[2:7]==[12000,28000,40000,1,'new']:print(*r)
    return opens
ctrl=test(old,'1o');assert any(r[-1]=='11' for r in ctrl) and all(r[-1]=='00' or r[5:7]==[1,'new'] for r in ctrl)
probe=test(current,'test')
with (D/'review/source-joints.csv').open('w',newline='')as fp:
    w=csv.writer(fp);w.writerow('rev contact A_us B_us interval_us restored grant input_AB run wait done credit ready fresh guard draw/health commands'.split());w.writerows(rows)
if any(r[-1]!='00' or r[9]!='00' or r[11]!='00' for r in probe):sys.exit('REJECT: one open creates a disarm window or admits another draw')
assert {r[1] for r in probe}=={'U1.16','U1.27'} and {r[7] for r in probe}=={'10','01'}
print('single-contact check passed, ideal pulls only. both-low control must remain detectable')
