"""Output contact breaks vs actual pin overrides. Ideal pulls, not analog proof."""
from timed import D,Device,decode
from renewal import first
import csv,hashlib,itertools
B=D/'board.json';p=decode(B)[0];assert __debug__
assert hashlib.sha256(B.read_bytes()).hexdigest()=='1e0fd2063c5195d0b62098ac52f185f1c4190b71af4a05e49b8eec1c5726ef51'
assert all(p[r][2]=='GND'and p[r][1]==n for r,n in [('R30','ARM'),('R42','RUN_A'),('R50','RUN_B')])
assert p['U1'][16]=='ARM' and p['U1'][20]=='DRAW_SENSE'and p['U1'][21]=='OK_SENSE'
assert p['R48'][1]==p['U24'][3]=='BOTH_OK' and p['R49'][1]==p['U24'][6]=='BOTH_DRAW'
rows=[]
for tag,override,mask in [('intact',{},'00'),('real disarm',{},'11'),('U1.16 open',{'ARM':0},None),('U20.11 open',{'RUN_A':0},'01'),('U23.11 open',{'RUN_B':0},'10')]:
    for heal,grant in itertools.product((0,1),repeat=2):
        d=Device(B);assert [d.drive(*e)for e in first]==['00']*5+['11','00']
        d.force=override
        assert d.drive('-' if tag=='real disarm'else'A',40000,mask)=='00'
        sample=[''.join(str(d.v[n+'_'+k])for k in 'AB')for n in ('RUN','WAIT','DONE','CREDIT','READY','FRESH','GUARD')]
        if heal:d.force={}
        assert d.drive('A',1000)=='00'
        if grant:assert d.drive('AK',1000)==d.drive('A',1000)=='00'
        y=d.drive('AD',1000);assert y==('11'if grant and tag!='intact'and (heal or tag=='real disarm')else '00')
        monitor=str(d.v['BOTH_DRAW'])+str(d.v['BOTH_OK']);assert monitor=='11'
        rows.append([tag,mask or 'source',heal,grant,*sample,monitor,y])
with (D/'review/source-joints.csv').open('w',newline='')as fp:
    w=csv.writer(fp);w.writerow('contact raw-low restored grant run wait done credit ready fresh guard draw/health commands'.split());w.writerows(rows)
for r in rows:
    if r[2]==r[3]==1:print(*r)
assert len({tuple(r[4:])for r in rows if r[0]!='intact'and r[2]==r[3]==1})==1
print('paired restart with ideal bias; no open-joint voltage or physical interruption claim')
